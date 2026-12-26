# Offer ZFS enrollment on the first interactive administrator login.
if [ -t 0 ] && [ -t 1 ] && [ -f /var/lib/nas-first-boot/pending ] && [ -d /sys/firmware/efi ]; then
    case $- in
        *i*)
            if /usr/bin/mokutil --sb-state 2>/dev/null | /usr/bin/grep -Fxq 'SecureBoot enabled'; then
                if [ "$(/usr/bin/id -u)" = 0 ]; then
                    /usr/local/sbin/nas-first-login
                elif /usr/bin/id -nG | /usr/bin/grep -qw wheel; then
                    echo 'AlmaLinux NAS will now finish Secure Boot setup for ZFS.'
                    /usr/bin/sudo /usr/local/sbin/nas-first-login
                fi
            fi ;;
    esac
fi
