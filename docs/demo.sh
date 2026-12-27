# The exact commands behind docs/demo.gif. Each line: caption | command
Load 500 synthetic Medicare patients (CMS DE-SynPUF, bundled) | denialtrail load
Denied lines by root cause, with what to do next and the SQL id behind each number | denialtrail why
One claim's lines are the evidence | denialtrail claim 887723387430462
A model-drafted appeal, checked sentence by sentence against that claim | denialtrail check examples/appeal_887723387430462.txt --claim 887723387430462 --line 4
An appeal written only from the record, plus what a person has to attach | denialtrail draft 887723387430462 --line 4
