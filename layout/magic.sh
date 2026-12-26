#!/bin/bash
# batch Magic (needs 8.3.7xx for the current PDK tech file): magic.sh script.tcl
M=${MAGIC:-$HOME/eda/magic-inst/bin/magic}
exec "$M" -dnull -noconsole -rcfile "${PDK_ROOT_IHP:-$HOME/eda/IHP-Open-PDK}/ihp-sg13g2/libs.tech/magic/ihp-sg13g2.magicrc" "$1" < /dev/null
