# Finding your dryer's programme list

The hOn Home Assistant integration doesn't expose the full programme list as
an entity - only the currently-selected one. To get the authoritative full
list (names and codes), use the `pyhOn` library the integration itself is
built on:

```bash
# on any machine with Python 3 - your Mac, the Pi, doesn't matter
python3 -m venv hon-venv
source hon-venv/bin/activate
pip install pyhOn
pyhOn
```

It prompts for your hOn app email and password, then dumps every registered
appliance's full command/programme data to the terminal.

Look for a block like:

```yaml
commands:
  startProgram:
    program:
      - Auto
      - Eco
      - hqd_eco
      - hqd_genius
      - iot_dry_100_custom
      ...
```

That's the complete, authoritative list for your specific appliance model -
every code accepted by `hon.start_program`'s `program` parameter.

## A gotcha: personal favourites look like extra programmes

If you've saved custom favourites in the hOn app (e.g. renamed or tweaked
settings on top of a standard programme), those show up in this dump as
*additional* entries with human-friendly names, distinct from the plain
`hqd_*`/`iot_dry_*` codes. They're personal to your account, not part of the
appliance's factory programme set, and won't necessarily exist for anyone
else's machine (or after a factory reset). Stick to the plain `hqd_*` /
`iot_dry_*` names for a portable, reliable menu.

## Getting max load / duration for each programme

Not present in the pyhOn dump in an obviously labelled way. The reliable
method: turn the dryer's dial to each programme you want on the menu and
read its actual max load/duration off the machine's own display or manual.
Home Assistant's `sensor.<dryer>_program_name` will confirm which code that
dial position corresponds to, so you can match them up.
