# Kaddam iPhone Restore

Kaddam is a desktop app that detects an iPhone in USB recovery mode and uses `idevicerestore` to erase it and install the latest signed iOS firmware available for that model. The restore needs internet access and several gigabytes of disk space.

Erasing permanently deletes data from the iPhone. The phone should restart to the **Hello** screen after a successful restore. If Activation Lock appears, recover the Apple Account password before completing setup at [iforgot.apple.com](https://iforgot.apple.com/).

## Install and launch

Run this on the computer the iPhone is plugged into. You need Python 3.10 or newer with Tk, plus recent versions of `irecovery` and `idevicerestore` on your PATH.

**Debian 13:** Install the desktop and USB dependencies.

```sh
sudo apt install python3-tk irecovery idevicerestore usbmuxd
```

If your distribution's USB tools do not recognize your iPhone, follow the upstream [libirecovery](https://github.com/libimobiledevice/libirecovery) and [idevicerestore](https://github.com/libimobiledevice/idevicerestore) installation guides for newer versions. On Linux, make sure `usbmuxd` is installed and can start when the device reconnects during the restore. Run the app as your desktop user.

**macOS:** Use [Python with Tk](https://www.python.org/downloads/macos/) and follow the two upstream installation guides above to install the USB tools. On **Windows**, use [Apple Devices to restore the phone](https://support.apple.com/en-us/118430).

From the Kaddam folder, launch the app.

```sh
python3 app.py
```

## Restore your iPhone

1. Select your iPhone model group and follow the instructions to enter recovery mode. The phone should display a cable and computer. Connect only the iPhone you want to restore.
2. Click **Detect iPhone** and check the device name. Click **Erase & Restore** and confirm.
3. Leave the phone connected while the tool downloads and installs iOS. Wait for **Hello** on the iPhone. If the restore fails, check the in-app log, cable, and network connection before trying again.

The restore tool uses `~/.kaddam/restore` as its working directory for downloads and any logs it writes. If the tool fails repeatedly on a Mac, the [Finder restore workflow](https://support.apple.com/en-us/118430) is also available.

## Tests

```sh
python3 -m unittest -v
```
