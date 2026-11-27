"""XMiR-Patcher: firmware patcher for Xiaomi routers.

Package layout:
  * top-level modules are both importable (`from xmir_patcher import gateway`)
    and runnable as tools via `python -m xmir_patcher.<name>`
    (e.g. `python -m xmir_patcher.connect6`);
  * `xmir_base` holds vendored third-party packages (fdt, telnetlib, ubireader).

Runtime files (config.txt, tmp/, outdir/, backups/, data/, firmware/, ...) are
resolved relative to the current working directory - run from the project root.
"""

__version__ = "0.1.0"
