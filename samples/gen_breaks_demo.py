#!/usr/bin/env python3
"""Writes samples/breaks-demo: a small set with one folder per kind of broken reference, to try every
case the agents repair (or ask about) in AEM.

    python3 samples/gen_breaks_demo.py samples/breaks-demo
    ./samples/load_breaks_demo.sh

Two versions of the same set, as with large-demo:

    v1/  every reference resolves
    v2/  the set after someone renamed, reworded, moved and removed things, without updating the
         topics that use them

The root map is at the top; each kind of break is in its own folder, with the topic that has the
broken reference and the file it pointed to. expected.json says, for each break, what a right answer is.

Made-up product ("Harbor Backup"); no customer content.
"""
import json
import os
import sys

TOPIC = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE topic PUBLIC "-//OASIS//DTD DITA Topic//EN" "topic.dtd">\n'
TASK = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE task PUBLIC "-//OASIS//DTD DITA Task//EN" "task.dtd">\n'
MAP = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE map PUBLIC "-//OASIS//DTD DITA Map//EN" "map.dtd">\n'
MAP_NAME = "breaks_guide.ditamap"


def topic(name, title, body, short=""):
    sd = "<shortdesc>%s</shortdesc>" % short if short else ""
    return TOPIC + '<topic id="%s"><title>%s</title>%s<body>%s</body></topic>\n' % (name, title, sd, body)


def task(name, title, steps, before="", after="", short=""):
    sd = "<shortdesc>%s</shortdesc>" % short if short else ""
    pre = "<prereq>%s</prereq>" % before if before else ""
    res = "<result>%s</result>" % after if after else ""
    return TASK + '<task id="%s"><title>%s</title>%s<taskbody>%s<steps>%s</steps>%s</taskbody></task>\n' % (
        name, title, sd, pre, "".join(steps), res)


# A list pulled in by conref still needs one <li> of its own: AEM's DTD check refuses "<ul conref=.../>"
# (1 Dec 2026), and then never turns the file's references into GUIDs.
def step(cmd, step_id=""):
    return '<step%s><cmd>%s</cmd></step>' % (' id="%s"' % step_id if step_id else "", cmd)


# ---- id-missing: an element's id was renamed; its text is the same -------------------------------------
OPEN_INSTALLER = "Open the Harbor Backup installer and choose <uicontrol>Install for all users</uicontrol>."


def install(open_id):
    return task("install", "Install the backup agent", [
        step("Download the installer from the Harbor Backup console."),
        step(OPEN_INSTALLER, open_id),
        step("Sign in with your organisation account when the installer asks."),
    ], short="Install the agent on each computer you want to back up.")


QUICK_START = task("quick_start", "Quick start", [
    step('Install the agent. If the installer does not start, see <xref href="install.dita#install/open-installer"/>.'),
    step("Choose the folders to back up."),
    step("Run the first backup."),
], short="Back up your first computer in three steps.")

# ---- wrong-content: the id was renamed AND the text was changed: the agents must ask -----------------------


def limits(size_id, size_text):
    return topic("limits", "Backup limits", '<p id="%s">%s</p><p id="max-files">A backup holds up to ten million files.</p>'
                 % (size_id, size_text), short="What one backup can hold.")


PLAN_BACKUP = topic("plan_backup", "Plan the size of a backup",
                    '<p>Before you choose the folders, check how much they hold.</p>'
                    '<p conref="limits.dita#limits/max-size"/>'
                    '<p>For more, see <xref href="limits.dita#limits/max-size">the size limit</xref>.</p>',
                    short="Choose folders that fit in one backup.")

# ---- target-not-found: a topic was moved to another file (found by its text) and one was removed -----------
RESTORE_FILES_BODY = ('<p>You can restore a single file, a folder or a whole computer.</p>'
                      '<p>Restored files keep the date they were backed up, not the date they were restored.</p>')
RESTORE_OLD = topic("restore_old", "Restoring files", RESTORE_FILES_BODY, short="Get files back from a backup.")
RESTORE_FILES = topic("restore_files", "Restore files", RESTORE_FILES_BODY, short="Get files back from a backup.")
LEGACY_AGENT = topic("legacy_agent", "The legacy agent (version 3)",
                     "<p>Version 3 of the agent backs up to a local disk only.</p>", short="The agent before version 4.")
RECOVER = topic("recover", "Recover after a lost computer",
                '<p>Install the agent on the new computer, then restore. See <xref href="restore_old.dita"/>.</p>'
                '<p>Computers that still run version 3 must be upgraded first: <xref href="legacy_agent.dita"/>.</p>',
                short="Put a lost computer's files on a new one.")

# ---- keyref-broken: keys renamed in the map ----------------------------------------------------------------
SUPPORT = topic("support", "Contact support", "<p>Support answers within one business day.</p>"
                "<p>Have your organisation id ready.</p>", short="How to reach the support team.")
GET_HELP = topic("get_help", "Get help",
                 '<p>If <keyword keyref="product-name"/> reports an error you cannot solve, '
                 '<xref keyref="support-portal">contact support</xref>.</p>',
                 short="Where to go when something goes wrong.")

# ---- conkeyref-broken: pieces reached through a key; one id renamed, one piece removed ---------------------
OVERWRITE_TEXT = "Restoring to the original place overwrites the files that are there now."
RETENTION_TEXT = "Deleted files are kept for 30 days, then removed for good."


def notes(overwrite_id, with_retention):
    body = '<note id="%s" type="warning">%s</note>' % (overwrite_id, OVERWRITE_TEXT)
    if with_retention:
        body += '<note id="retention" type="note">%s</note>' % RETENTION_TEXT
    return topic("notes", "Shared notes", body, short="Notes that other topics reuse.")


RESTORE_DB = task("restore_db", "Restore a database backup", [
    step("Stop the database service."),
    step("Choose the backup to restore and select <uicontrol>Restore</uicontrol>."),
    step("Start the database service."),
], before='<note conkeyref="shared-notes/data-loss"/>', after='<note conkeyref="shared-notes/retention"/>',
    short="Put a database back as it was at the time of a backup.")

# ---- reused-content: conrefs into a shared file; a piece moved to another file, one renamed ----------------
ENCRYPTION = "Backups are encrypted with AES-256 before they leave the computer."
PREREQS = "<li>An organisation account with the Backup admin role.</li><li>At least 2 GB of free disk space.</li>"


def common(v2):
    if v2:
        return topic("common", "Common text", '<ul id="before-you-start">%s</ul>' % PREREQS,
                     short="Text that several topics reuse.")
    return topic("common", "Common text", '<p id="encryption">%s</p><ul id="prereqs">%s</ul>' % (ENCRYPTION, PREREQS),
                 short="Text that several topics reuse.")


SECURITY_TEXT = topic("security_text", "Security text", '<p id="encryption-at-rest">%s</p>' % ENCRYPTION,
                      short="Security statements that several topics reuse.")
ENCRYPT = topic("encrypt", "How backups are protected",
                '<p conref="common.dita#common/encryption"/><p>Only your organisation holds the key.</p>',
                short="Encryption of backups.")
PREPARE = task("prepare", "Prepare a computer for backup", [
    step("Check the computer meets the requirements below."),
    step("Install the agent."),
], before='<ul conref="common.dita#common/prereqs"><li/></ul><p conref="common.dita#common/encryption"/>',
    short="What a computer needs before its first backup.")


def the_map(v2):
    support_key = "help-center" if v2 else "support-portal"
    name_key = "product" if v2 else "product-name"
    target_files = ["restore_files.dita"] if v2 else ["restore_old.dita", "legacy_agent.dita"]
    refs = [
        ("id-missing", ["install.dita", "quick_start.dita"]),
        ("wrong-content", ["limits.dita", "plan_backup.dita"]),
        ("target-not-found", target_files + ["recover.dita"]),
        ("keyref-broken", ["support.dita", "get_help.dita"]),
        ("conkeyref-broken", ["notes.dita", "restore_db.dita"]),
        ("reused-content", ["common.dita"] + (["security_text.dita"] if v2 else []) + ["encrypt.dita", "prepare.dita"]),
    ]
    heads = "".join('<topichead navtitle="%s">%s</topichead>' % (folder, "".join(
        '<topicref href="%s/%s"/>' % (folder, f) for f in files)) for folder, files in refs)
    keys = ('<keydef keys="%s"><topicmeta><keywords><keyword>Harbor Backup</keyword></keywords></topicmeta></keydef>'
            '<keydef keys="%s" href="keyref-broken/support.dita"/>'
            '<keydef keys="shared-notes" href="conkeyref-broken/notes.dita"/>') % (name_key, support_key)
    return MAP + "<map><title>Harbor Backup: broken references by kind</title>%s%s</map>\n" % (keys, heads)


def versions():
    v1 = {
        "id-missing/install.dita": install("open-installer"),
        "id-missing/quick_start.dita": QUICK_START,
        "wrong-content/limits.dita": limits("max-size", "A backup can hold up to 2 TB."),
        "wrong-content/plan_backup.dita": PLAN_BACKUP,
        "target-not-found/restore_old.dita": RESTORE_OLD,
        "target-not-found/legacy_agent.dita": LEGACY_AGENT,
        "target-not-found/recover.dita": RECOVER,
        "keyref-broken/support.dita": SUPPORT,
        "keyref-broken/get_help.dita": GET_HELP,
        "conkeyref-broken/notes.dita": notes("data-loss", True),
        "conkeyref-broken/restore_db.dita": RESTORE_DB,
        "reused-content/common.dita": common(False),
        "reused-content/encrypt.dita": ENCRYPT,
        "reused-content/prepare.dita": PREPARE,
        MAP_NAME: the_map(False),
    }
    v2 = dict(v1)
    v2.update({
        "id-missing/install.dita": install("start-installer"),
        "wrong-content/limits.dita": limits("size-limit", "A backup can hold up to 5 TB."),
        "target-not-found/restore_files.dita": RESTORE_FILES,
        "conkeyref-broken/notes.dita": notes("overwrite-warning", False),
        "reused-content/common.dita": common(True),
        "reused-content/security_text.dita": SECURITY_TEXT,
        MAP_NAME: the_map(True),
    })
    for gone in ("target-not-found/restore_old.dita", "target-not-found/legacy_agent.dita"):
        del v2[gone]
    return v1, v2


EXPECTED = {
    "id-missing": [{"in": "quick_start.dita", "was": "install.dita#install/open-installer",
                    "right": "install.dita#install/start-installer", "how": "id renamed, same text: ready (history)"}],
    "wrong-content": [{"in": "plan_backup.dita (conref and xref)", "was": "limits.dita#limits/max-size",
                       "right": "limits.dita#limits/size-limit",
                       "how": "id renamed and 2 TB became 5 TB: the author is asked, with both texts"}],
    "target-not-found": [
        {"in": "recover.dita", "was": "restore_old.dita", "right": "restore_files.dita",
         "how": "file removed, its text now in a new file: found by its text, to review"},
        {"in": "recover.dita", "was": "legacy_agent.dita", "right": None,
         "how": "file removed, nothing replaces it: content is gone (remove the link, or put the file back)"}],
    "keyref-broken": [
        {"in": "get_help.dita", "was": "keyref support-portal", "right": "help-center", "how": "key renamed in the map"},
        {"in": "get_help.dita", "was": "keyref product-name", "right": "product", "how": "text key renamed in the map"}],
    "conkeyref-broken": [
        {"in": "restore_db.dita", "was": "shared-notes/data-loss", "right": "shared-notes/overwrite-warning",
         "how": "id renamed behind the key, same text: ready (history)"},
        {"in": "restore_db.dita", "was": "shared-notes/retention", "right": None,
         "how": "note removed: content is gone (put back, keep the text, or remove)"}],
    "reused-content": [
        {"in": "encrypt.dita, prepare.dita", "was": "common.dita#common/encryption",
         "right": "security_text.dita#security_text/encryption-at-rest", "how": "piece moved to another file, same text"},
        {"in": "prepare.dita", "was": "common.dita#common/prereqs", "right": "common.dita#common/before-you-start",
         "how": "id renamed in the same file, same list: ready (history)"}],
}


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "breaks-demo")
    for name, files in zip(("v1", "v2"), versions()):
        for path, text in files.items():
            full = os.path.join(root, name, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w") as f:
                f.write(text)
    with open(os.path.join(root, "expected.json"), "w") as f:
        json.dump(EXPECTED, f, indent=2)
        f.write("\n")
    print("wrote %s" % root)
