<?xml version="1.0" encoding="UTF-8"?>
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
  <pattern><rule context="p | cmd"><assert id="h-no-click" test="not(matches(., '(^|\W)Click(\W|$)'))" role="info">Write "Select", not "Click".</assert></rule></pattern>
  <pattern><rule context="p | cmd"><assert id="h-no-please" test="not(matches(., '(^|\W)[Pp]lease(\W|$)'))" role="info">Instructions do not say "please".</assert></rule></pattern>
</schema>
