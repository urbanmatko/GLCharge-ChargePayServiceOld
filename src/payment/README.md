# Payment API
All the endpoints are in Postman file

## Lib
`catlib.dat` file is automaticly generated, you only need correct `libccat.so` file in the lib directory.

## Debian port configuration
Use the following command to get devide info (replace `/dev/path_to_device` with correct path).

```
udevadm info -a -p  $(udevadm info -q path -n /dev/path_to_device)
```

To find correct dev path go to `/dev` directory and list entire directory (`ls -la`). If its the first time card reader is connected to the system it should be `/dev/ttyACM0` (in most cases thats the correct path) or it could also be `ttyACM1`, `ttyACM2`, `ttyACM3`, etc...

create file `10-local.rules` in `/etc/udev/rules.d/` (command for creating files is `touch file_name` - so `touch 10-local.rules`).

Add the following line in that file.
You can exit files by using command `nano file_name`.

If you are missing `nano` you can install it with following command `sudo apt install nano` or `apt install nano` if you are root user.


```
ACTION=="add", ATTRS{idVendor}=="0403", ATTRS{idProduct}=="6001", SYMLINK+="payment"
```

replace `ATTRS{idVendor}` and `ATTRS{idProduct}` with correct numbers (form `udevadm info` command).

In our case ATTRS{manufacturer} should be `Uniform Industrial Corp.`.

Save your file (`Ctrl + C` then `Y` in nano).

On next connection your device path will be `/dev/payment`.

### Step-by-step documentation for dumb people
1. Find your device (command: `cd /dev` then `ls -la`) - device should be `ttyACM0`
2. Go to `/etc/udev/rules.d` (command: `cd /etc/udev/rules.d`)
3. Create config file (command: `touch 10-local.rules`)
4. Edit the file (command: `nano 10-local.rules`)
5. Get device data (Command: `udevadm info -a -p  $(udevadm info -q path -n /dev/ttyAM0)`) on case your device is on different port, CHANGE IT!
6. Copy and pase output from `udevadm` you can also pipe it by using `>` oprator.
In that case `udevadm info -a -p  $(udevadm info -q path -n /dev/ttyAM0) > deviceinfo.txt`. Now your info file is in root directory (`/deviceinfo.txt`).
7. Find your device in `udevadm` (manufacturer should be `Uniform Industrial Corp.`) and get yourself some of that sweet `idProduct` and `idVendor` numbers.
8. Use the following line replace `idVendor` and `idProduct` number, and save your file (`Ctrl + C`)
```
ACTION=="add", ATTRS{idVendor}=="0403", ATTRS{idProduct}=="6001", SYMLINK+="payment"
```
9. Reconnect the device
10. Your device path is not `/dev/payment`