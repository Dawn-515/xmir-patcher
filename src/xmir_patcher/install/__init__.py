"""Feature installers operating on a rooted device (SSH/telnet required).

install_ssh / install_fw / install_lang / install_bl / unlock_features /
activate_boot / create_backup. They share the persistence mechanism
(/etc/crontabs/patches + crontab + firewall include).
"""
