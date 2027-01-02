# Example Vault Structure

The owner defines the directory structure according to
their practical needs.

The following structure is illustrative and does not
contain personal information from the reference deployment.

~~~text
vault/
├── 00 - Inbox/
├── 01 - Projects/
│   └── Example application/
├── 02 - Areas/
│   └── Learning/
├── 03 - Resources/
│   └── Software development/
│       └── UI Design/
│           └── Colours/
├── 04 - Archives/
├── attachments/
│   ├── Projects/
│   ├── Areas/
│   ├── Resources/
│   └── Archives/
├── trash/
└── index.md
~~~

Subdirectories are created only when justified by actual
knowledge management needs.

The `attachments/` and `trash/` directories are auxiliary storage
locations outside the PARA hierarchy. Discarded notes are stored
directly in `trash/`, without reproducing their original hierarchy.
