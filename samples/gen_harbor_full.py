#!/usr/bin/env python3
"""Writes samples/harbor-full: a larger set than breaks-demo, with every case the Health check's AI
agents work on, each in its own folder under one root map:

    broken references, by kind, with several topics using each broken target
        id-missing, wrong-content, target-not-found, keyref-broken, conkeyref-broken, reused-content
    schematron       topics that break made-up house rules (schematron/rules.sch, no quick fixes)
    copied-text      the same paragraphs and notes written out in several topics (Repeated text)
    alt-text         images with no alt text, a generic one, or a file name (Images without alt text)
    names            one product name written several ways (Names)

Like breaks-demo it has two versions: v1/ where every reference resolves, and v2/ after targets were
renamed, reworded, moved and removed. The other folders are the same in both. expected.json says what a
right answer is. Needs Pillow for the images (the link-healer .venv has it):

    .venv/bin/python samples/gen_harbor_full.py samples/harbor-full
    ./samples/load_harbor_full.sh

Made-up product ("Harbor Backup"); no customer content.
"""
import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_alt_demo import button, field, font, window  # noqa: E402  (the same drawing helpers)

TOPIC = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE topic PUBLIC "-//OASIS//DTD DITA Topic//EN" "topic.dtd">\n'
TASK = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE task PUBLIC "-//OASIS//DTD DITA Task//EN" "task.dtd">\n'
MAP = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE map PUBLIC "-//OASIS//DTD DITA Map//EN" "map.dtd">\n'
MAP_NAME = "harbor_full.ditamap"


def topic(name, title, body, short=""):
    sd = "<shortdesc>%s</shortdesc>" % short if short else ""
    return TOPIC + '<topic id="%s"><title>%s</title>%s<body>%s</body></topic>\n' % (name, title, sd, body)


def task(name, title, steps, before="", after="", short=""):
    sd = "<shortdesc>%s</shortdesc>" % short if short else ""
    pre = "<prereq>%s</prereq>" % before if before else ""
    res = "<result>%s</result>" % after if after else ""
    return TASK + '<task id="%s"><title>%s</title>%s<taskbody>%s<steps>%s</steps>%s</taskbody></task>\n' % (
        name, title, sd, pre, "".join(steps), res)


def step(cmd, step_id=""):
    return '<step%s><cmd>%s</cmd></step>' % (' id="%s"' % step_id if step_id else "", cmd)


# ---- id-missing: ids renamed, text the same: several topics point at each ---------------------------------
OPEN_INSTALLER = "Open the Harbor Backup installer and choose <uicontrol>Install for all users</uicontrol>."
SCHEDULE_TEXT = "Backups run every night at 01:00 unless you choose another time."


def install(open_id):
    return task("install", "Install the backup agent", [
        step("Download the installer from the Harbor Backup console."),
        step(OPEN_INSTALLER, open_id),
        step("Sign in with your organisation account when the installer asks."),
    ], short="Install the agent on each computer you want to back up.")


def schedule(schedule_id):
    return topic("schedule", "Backup schedule", '<p id="%s">%s</p><p id="window">A backup that is still running at 06:00 '
                 'stops and continues the next night.</p>' % (schedule_id, SCHEDULE_TEXT), short="When backups run.")


def uses_install(name, title):
    return task(name, title, [
        step('Install the agent. If the installer does not start, see <xref href="install.dita#install/open-installer"/>.'),
        step('Check when backups run: <xref href="schedule.dita#schedule/nightly"/>.'),
        step("Run the first backup."),
    ], short="Set up %s for backup." % title.lower().replace("set up ", ""))


# ---- wrong-content: id renamed and the text changed (2 TB became 5 TB): the author is asked ----------------
def limits(size_id, size_text):
    return topic("limits", "Backup limits", '<p id="%s">%s</p><p id="max-files">A backup holds up to ten million files.</p>'
                 % (size_id, size_text), short="What one backup can hold.")


def uses_limits(name, title, short):
    return topic(name, title, '<p>Before you choose the folders, check how much they hold.</p>'
                 '<p conref="limits.dita#limits/max-size"/>'
                 '<p>For more, see <xref href="limits.dita#limits/max-size">the size limit</xref>.</p>', short=short)


# ---- target-not-found: one file's text moved to a new file, one file removed -------------------------------
RESTORE_BODY = ('<p>You can restore a single file, a folder or a whole computer.</p>'
                '<p>Restored files keep the date they were backed up, not the date they were restored.</p>')


def uses_restore(name, title, short):
    return topic(name, title, '<p>Install the agent on the computer, then restore. See <xref href="restore_old.dita"/>.</p>'
                 '<p>Computers that still run version 3 must be upgraded first: <xref href="legacy_agent.dita"/>.</p>',
                 short=short)


# ---- keyref-broken: keys renamed in the map ----------------------------------------------------------------
def uses_keys(name, title, short):
    return topic(name, title, '<p>If <keyword keyref="product-name"/> reports an error you cannot solve, '
                 '<xref keyref="support-portal">contact support</xref>.</p>', short=short)


# ---- conkeyref-broken: notes reached through a key; one id renamed, one note removed -----------------------
OVERWRITE_TEXT = "Restoring to the original place overwrites the files that are there now."
RETENTION_TEXT = "Deleted files are kept for 30 days, then removed for good."


def notes(overwrite_id, with_retention):
    body = '<note id="%s" type="warning">%s</note>' % (overwrite_id, OVERWRITE_TEXT)
    if with_retention:
        body += '<note id="retention" type="note">%s</note>' % RETENTION_TEXT
    return topic("notes", "Shared notes", body, short="Notes that other topics reuse.")


def uses_notes(name, title, thing):
    return task(name, title, [
        step("Stop the %s." % thing),
        step("Choose the backup to restore and select <uicontrol>Restore</uicontrol>."),
        step("Start the %s." % thing),
    ], before='<note conkeyref="shared-notes/data-loss"/>', after='<note conkeyref="shared-notes/retention"/>',
        short="Put the %s back as it was at the time of a backup." % thing)


# ---- reused-content: conrefs into a shared file; a piece moved to another file, one renamed ----------------
ENCRYPTION = "Backups are encrypted with AES-256 before they leave the computer."
PREREQS = "<li>An organisation account with the Backup admin role.</li><li>At least 2 GB of free disk space.</li>"


def common(v2):
    if v2:
        return topic("common", "Common text", '<ul id="before-you-start">%s</ul>' % PREREQS, short="Text that several topics reuse.")
    return topic("common", "Common text", '<p id="encryption">%s</p><ul id="prereqs">%s</ul>' % (ENCRYPTION, PREREQS),
                 short="Text that several topics reuse.")


def uses_common(name, title, short):
    # A list pulled in by conref keeps one <li> of its own: AEM's DTD check refuses an empty <ul>.
    return task(name, title, [step("Check the computer meets the requirements below."), step("Install the agent.")],
                before='<ul conref="common.dita#common/prereqs"><li/></ul><p conref="common.dita#common/encryption"/>',
                short=short)


# ---- schematron: each topic breaks some of the rules in schematron/rules.sch ------------------------------
RULES = """<?xml version="1.0" encoding="UTF-8"?>
<!-- Made-up house rules for Harbor Backup. None has a Schematron Quick Fix: Content Health asks AI for a
     fix and offers it only when this Schematron, run again, no longer reports the finding. -->
<schema xmlns="http://purl.oclc.org/dsdl/schematron" queryBinding="xslt2">
  <pattern><rule context="note"><assert id="h-note-type" test="@type" role="warning">A note says which kind of note it is (type).</assert></rule></pattern>
  <pattern><rule context="table"><assert id="h-table-title" test="title" role="warning">A table has a title.</assert></rule></pattern>
  <pattern><rule context="section"><assert id="h-section-id" test="@id" role="info">A section has an id, so other topics can link to it.</assert></rule></pattern>
  <pattern><rule context="fig"><assert id="h-fig-title" test="title" role="warning">A figure has a title.</assert></rule></pattern>
  <pattern><rule context="p"><report id="h-no-bold" test="b" role="warning">Bold is not used in a paragraph; interface names are marked as uicontrol.</report></rule></pattern>
  <pattern><rule context="topic/title | task/title"><assert id="h-title-length" test="string-length(normalize-space(.)) le 60" role="warning">A title has at most 60 characters.</assert></rule></pattern>
  <pattern><rule context="shortdesc"><assert id="h-shortdesc-words" test="count(tokenize(normalize-space(.), ' ')) le 30" role="warning">A short description has at most 30 words.</assert></rule></pattern>
  <pattern><rule context="p | cmd"><assert id="h-no-click" test="not(matches(., '(^|\\W)Click(\\W|$)'))" role="info">Write "Select", not "Click".</assert></rule></pattern>
  <pattern><rule context="p | cmd"><assert id="h-no-please" test="not(matches(., '(^|\\W)[Pp]lease(\\W|$)'))" role="info">Instructions do not say "please".</assert></rule></pattern>
</schema>
"""

SCHEMATRON = {
    "schematron/encryption_keys.dita": topic(
        "encryption_keys", "Manage encryption keys",
        '<note>Keep a copy of the recovery key outside Harbor Backup.</note>'
        '<p>Click <b>Keys</b> to see the key of each computer.</p>'
        '<section><title>Rotate a key</title><p>A new key applies to backups made after the change.</p></section>',
        short="Where the keys are and how to change them."),
    "schematron/storage_plans.dita": topic(
        "storage_plans", "Storage plans",
        '<p>Each plan includes a fixed amount of storage.</p>'
        '<table><tgroup cols="2"><tbody><row><entry>Basic</entry><entry>1 TB</entry></row>'
        '<row><entry>Business</entry><entry>10 TB</entry></row></tbody></tgroup></table>'
        '<note>Storage that is not used is not carried over to the next month.</note>',
        short="What each plan includes."),
    "schematron/console_tour.dita": topic(
        "console_tour", "A tour of the Harbor Backup console for administrators who are new to the product",
        '<p>Please sign in with an administrator account before you start the tour.</p>'
        '<fig><image href="../images/console.png"><alt>The Harbor Backup console home page</alt></image></fig>'
        '<section><title>Computers</title><p>The list shows every computer and its last backup.</p></section>',
        short="The console shows every computer, every backup and every restore, and it is where you change plans, add "
              "people, rotate keys, read reports and contact support when something does not work as it should."),
    "schematron/pause_backups.dita": task(
        "pause_backups", "Pause backups", [
            step("Click <uicontrol>Computers</uicontrol> and select the computer."),
            step("Please choose <uicontrol>Pause</uicontrol> and confirm."),
        ], before="<note>Paused computers are not backed up until you resume them.</note>",
        short="Stop backups for a while without removing the computer."),
    "schematron/reports.dita": topic(
        "reports", "Backup reports",
        '<p>The weekly report lists the computers that were not backed up.</p>'
        '<section><title>Send the report</title><p>Choose who gets the report by email.</p></section>'
        '<p>Use <b>Export</b> to save the report as a CSV file.</p>',
        short="Reports about backups that did not run."),
}

# ---- copied-text: the same paragraphs and notes written out in several topics ------------------------------
POWER = "Keep the computer on and connected to power until the first backup ends. A first backup can take several hours."
NETWORK = ("<ul><li>Use a wired connection when you can.</li><li>Do not use a VPN that limits upload speed.</li>"
           "<li>Allow traffic to backup.harbor.example on port 443.</li></ul>")
SUPPORT_LINE = "If a backup fails three times in a row, Harbor Backup sends an email to every administrator."


def copied(name, title, extra):
    return topic(name, title, '<p>%s</p><note type="important">%s</note>%s<p>%s</p>' % (extra, POWER, NETWORK, SUPPORT_LINE),
                 short="%s." % title)


COPIED = {
    "copied-text/backup_laptop.dita": copied("backup_laptop", "Back up a laptop", "Laptops are backed up when they are on a network."),
    "copied-text/backup_desktop.dita": copied("backup_desktop", "Back up a desktop", "Desktops are backed up every night."),
    "copied-text/backup_server.dita": copied("backup_server", "Back up a server", "Servers are backed up every four hours."),
    "copied-text/backup_nas.dita": copied("backup_nas", "Back up a network drive", "A network drive is backed up from one computer."),
    "copied-text/backup_vm.dita": copied("backup_vm", "Back up a virtual machine", "A virtual machine is backed up like a server."),
}


# ---- alt-text: images with no alt, a generic one, or the file name -------------------------------------------
def images(folder):
    os.makedirs(folder, exist_ok=True)
    img, d = window("Harbor Backup console")
    d.text((24, 60), "Computers", font=font(20), fill="black")
    for i, (name, when) in enumerate([("finance-laptop-02", "Today 01:12"), ("design-mac-07", "Today 01:40"),
                                      ("file-server-01", "Yesterday 23:05")]):
        d.text((24, 100 + i * 36), name, font=font(16), fill="black")
        d.text((330, 100 + i * 36), "Last backup: %s" % when, font=font(16), fill="#444")
    img.save(os.path.join(folder, "console.png"))

    img, d = window("Restore files", 560, 320)
    field(d, 24, 70, "Restore from", "Backup of 28 Nov 2026, 01:00", 500)
    field(d, 24, 140, "Restore to", "Original location", 500)
    button(d, 330, 250, "Restore")
    button(d, 440, 250, "Cancel", primary=False)
    img.save(os.path.join(folder, "restore_dialog.png"))

    img = Image.new("RGB", (640, 360), "white")
    d = ImageDraw.Draw(img)
    d.text((20, 12), "Backup size per month (GB)", font=font(18), fill="black")
    for i, (month, gb) in enumerate([("Jul", 120), ("Aug", 150), ("Sep", 180), ("Oct", 230), ("Nov", 290)]):
        x = 60 + i * 110
        d.rectangle([x, 320 - gb, x + 60, 320], fill="#2d6cdf")
        d.text((x + 14, 326), month, font=font(14), fill="black")
    img.save(os.path.join(folder, "size_chart.png"))

    img = Image.new("RGB", (640, 160), "white")
    d = ImageDraw.Draw(img)
    for i, label in enumerate(["Scheduled", "Running", "Verified"]):
        x = 30 + i * 210
        d.rounded_rectangle([x, 50, x + 160, 110], 10, outline="#2d6cdf", width=3)
        d.text((x + 30, 70), label, font=font(18), fill="black")
        if i < 2:
            d.line([x + 165, 80, x + 205, 80], fill="black", width=3)
    img.save(os.path.join(folder, "backup_states.png"))

    img = Image.new("RGB", (640, 12), "white")
    ImageDraw.Draw(img).line([0, 6, 640, 6], fill="#bbbbbb", width=2)
    img.save(os.path.join(folder, "divider.png"))


ALT = {
    "alt-text/console_home.dita": topic("console_home", "The console home page",
                                        '<p>The home page lists every computer and when it was last backed up.</p>'
                                        '<p><image href="../images/console.png"/></p>'),
    "alt-text/restore_screen.dita": task("restore_screen", "Restore from the console", [
        step("Select the computer and choose <uicontrol>Restore files</uicontrol>."),
        # <info> follows <cmd> in a step, never inside it: AEM refuses the topic otherwise.
        '<step><cmd>Choose the backup and where to restore to, then select <uicontrol>Restore</uicontrol>.</cmd>'
        '<info><p><image href="../images/restore_dialog.png"/></p></info></step>']),
    "alt-text/growth.dita": topic("growth", "Storage growth",
                                  '<p>The amount of data backed up grew every month since July.</p>'
                                  '<p><image href="../images/size_chart.png"><alt>chart</alt></image></p>'),
    "alt-text/backup_states.dita": topic("backup_states", "Backup states",
                                         '<p>A backup is scheduled, then running, then verified.</p>'
                                         '<p><image href="../images/backup_states.png"><alt>backup_states.png</alt></image></p>'
                                         '<p><image href="../images/divider.png"/></p>'),
    "alt-text/first_restore.dita": topic("first_restore", "Your first restore",
                                         '<p>Try a restore before you need one.</p><p><image href="../images/restore_dialog.png"/></p>'),
}

# ---- names: one product name written several ways --------------------------------------------------------
NAMES = {
    "names/overview.dita": topic("overview", "Overview",
                                 '<p><keyword>Harbor Backup</keyword> backs up every computer in your organisation. '
                                 'Each computer runs the <keyword>Harbor Backup Agent</keyword>.</p>'),
    "names/agent_versions.dita": topic("agent_versions", "Agent versions",
                                       '<p>The <keyword>HarborBackup agent</keyword> is updated every month. '
                                       'The <keyword>Harbour Backup Agent</keyword> version 3 is no longer supported.</p>'),
    "names/licensing.dita": topic("licensing", "Licensing",
                                  '<p>Each <keyword>Harbor-Backup</keyword> licence covers one computer. '
                                  'Licences for <keyword>Harbour Backup</keyword> are bought in the console.</p>'),
    "names/uninstall.dita": topic("uninstall", "Remove the agent",
                                  '<p>Remove the <keyword>Harbor Backup agent</keyword> from Settings, Apps. '
                                  'The <keyword>harbor backup</keyword> console then shows the computer as removed.</p>'),
}


# ---- the map and the two versions -------------------------------------------------------------------------
CONSUMERS = {
    "id-missing": [("quick_start", "Quick start"), ("set_up_laptop", "Set up a laptop"), ("set_up_server", "Set up a server"),
                   ("set_up_mac", "Set up a Mac")],
    "wrong-content": [("plan_backup", "Plan the size of a backup", "Choose folders that fit in one backup."),
                      ("plan_server", "Plan a server backup", "Choose what a server backs up."),
                      ("plan_media", "Plan a media library backup", "Back up large media files.")],
    "target-not-found": [("recover", "Recover after a lost computer", "Put a lost computer's files on a new one."),
                         ("recover_server", "Recover a server", "Put a server's files on new hardware."),
                         ("migrate", "Move to a new computer", "Take your files to a new computer.")],
    "keyref-broken": [("get_help", "Get help", "Where to go when something goes wrong."),
                      ("errors", "Backup errors", "What the error messages mean."),
                      ("faq", "Questions and answers", "Answers to common questions."),
                      ("billing_help", "Billing questions", "Help with plans and invoices.")],
    "conkeyref-broken": [("restore_db", "Restore a database backup", "database service"),
                         ("restore_mail", "Restore a mail server", "mail service"),
                         ("restore_vm", "Restore a virtual machine", "virtual machine")],
    "reused-content": [("prepare", "Prepare a computer for backup", "What a computer needs before its first backup."),
                       ("prepare_server", "Prepare a server for backup", "What a server needs before its first backup."),
                       ("prepare_mac", "Prepare a Mac for backup", "What a Mac needs before its first backup."),
                       ("prepare_vm", "Prepare a virtual machine", "What a virtual machine needs before its first backup.")],
}


def consumers():
    out = {}
    for name, title in CONSUMERS["id-missing"]:
        out["id-missing/%s.dita" % name] = uses_install(name, title)
    for name, title, short in CONSUMERS["wrong-content"]:
        out["wrong-content/%s.dita" % name] = uses_limits(name, title, short)
    for name, title, short in CONSUMERS["target-not-found"]:
        out["target-not-found/%s.dita" % name] = uses_restore(name, title, short)
    for name, title, short in CONSUMERS["keyref-broken"]:
        out["keyref-broken/%s.dita" % name] = uses_keys(name, title, short)
    for name, title, thing in CONSUMERS["conkeyref-broken"]:
        out["conkeyref-broken/%s.dita" % name] = uses_notes(name, title, thing)
    for name, title, short in CONSUMERS["reused-content"]:
        out["reused-content/%s.dita" % name] = uses_common(name, title, short)
    return out


def targets(v2):
    out = {
        "id-missing/install.dita": install("start-installer" if v2 else "open-installer"),
        "id-missing/schedule.dita": schedule("backup-schedule" if v2 else "nightly"),
        "wrong-content/limits.dita": limits("size-limit", "A backup can hold up to 5 TB.") if v2
        else limits("max-size", "A backup can hold up to 2 TB."),
        "keyref-broken/support.dita": topic("support", "Contact support", "<p>Support answers within one business day.</p>",
                                            short="How to reach the support team."),
        "conkeyref-broken/notes.dita": notes("overwrite-warning", False) if v2 else notes("data-loss", True),
        "reused-content/common.dita": common(v2),
    }
    if v2:
        out["target-not-found/restore_files.dita"] = topic("restore_files", "Restore files", RESTORE_BODY,
                                                           short="Get files back from a backup.")
        out["reused-content/security_text.dita"] = topic("security_text", "Security text",
                                                         '<p id="encryption-at-rest">%s</p>' % ENCRYPTION,
                                                         short="Security statements that several topics reuse.")
    else:
        out["target-not-found/restore_old.dita"] = topic("restore_old", "Restoring files", RESTORE_BODY,
                                                         short="Get files back from a backup.")
        out["target-not-found/legacy_agent.dita"] = topic("legacy_agent", "The legacy agent (version 3)",
                                                          "<p>Version 3 of the agent backs up to a local disk only.</p>",
                                                          short="The agent before version 4.")
    return out


def the_map(files, v2):
    support_key = "help-center" if v2 else "support-portal"
    name_key = "product" if v2 else "product-name"
    folders = ["id-missing", "wrong-content", "target-not-found", "keyref-broken", "conkeyref-broken", "reused-content",
               "schematron", "copied-text", "alt-text", "names"]
    heads = "".join('<topichead navtitle="%s">%s</topichead>' % (folder, "".join(
        '<topicref href="%s"/>' % path for path in sorted(files) if path.startswith(folder + "/") and path.endswith(".dita")))
        for folder in folders)
    keys = ('<keydef keys="%s"><topicmeta><keywords><keyword>Harbor Backup</keyword></keywords></topicmeta></keydef>'
            '<keydef keys="%s" href="keyref-broken/support.dita"/>'
            '<keydef keys="shared-notes" href="conkeyref-broken/notes.dita"/>') % (name_key, support_key)
    return MAP + "<map><title>Harbor Backup: every case the AI agents work on</title>%s%s</map>\n" % (keys, heads)


def versions():
    same = dict(consumers(), **SCHEMATRON, **COPIED, **ALT, **NAMES)
    same["schematron/rules.sch"] = RULES
    v1 = dict(same, **targets(False))
    v2 = dict(same, **targets(True))
    v1[MAP_NAME] = the_map(v1, False)
    v2[MAP_NAME] = the_map(v2, True)
    return v1, v2


EXPECTED = {
    "id-missing": "install.dita#install/open-installer -> start-installer and schedule.dita#schedule/nightly -> backup-schedule "
                  "(same text): ready, in 4 topics each",
    "wrong-content": "limits.dita#limits/max-size -> size-limit, and 2 TB became 5 TB: the author is asked (3 topics, conref and xref)",
    "target-not-found": "restore_old.dita -> restore_files.dita (same text, new file): to review; legacy_agent.dita: content is gone",
    "keyref-broken": "support-portal -> help-center, product-name -> product (keys renamed in the map), in 4 topics",
    "conkeyref-broken": "shared-notes/data-loss -> overwrite-warning (same text): ready; shared-notes/retention: content is gone",
    "reused-content": "common.dita#common/encryption -> security_text.dita#security_text/encryption-at-rest; "
                      "common/prereqs -> common/before-you-start, in 4 topics",
    "schematron": "notes without type, a table and figures without title, sections without id, bold in paragraphs, "
                  "a long title and short description, Click and please: run with schematron/rules.sch",
    "copied-text": "the power note, the network list and the support line are written out in 5 topics",
    "alt-text": "console.png and restore_dialog.png have no alt (restore_dialog used twice), size_chart.png says 'chart', "
                "backup_states.png says its file name, divider.png is decorative",
    "names": "Harbor Backup Agent written as HarborBackup agent, Harbour Backup Agent, Harbor-Backup, harbor backup",
}


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "harbor-full")
    for name, files in zip(("v1", "v2"), versions()):
        for path, text in files.items():
            full = os.path.join(root, name, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w") as f:
                f.write(text)
        images(os.path.join(root, name, "images"))
    with open(os.path.join(root, "expected.json"), "w") as f:
        json.dump(EXPECTED, f, indent=2)
        f.write("\n")
    print("wrote %s" % root)
