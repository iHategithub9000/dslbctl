#!/usr/bin/python3
import os, re, shlex, sys, socket, struct, secrets, subprocess
from pprint import pprint

if not sys.platform.startswith("linux"):
    raise OSError("DSLBCTL only supports Linux")

ELIGIBLE_PRODIDS = [
    0x09CC, # DualShock 4 v2
    0x05C4, # DualShock 4 v1
    0x0CE6, # DualSense
    0x0DF2  # DualSense Edge
]
ELIGIBLE_VENDID = 0x054c # Sony
EXCLUDED = ["Motion Sensors", "Touchpad"]


def fileop(path, content=None):
    if content is None:
        with open(path, "r", encoding="utf-8") as file:
            return file.read()
    else:
        with open(path, "w", encoding="utf-8") as file:
            file.write(content)

def parse_input_device_fields(rblock):
    fields = {}

    for line in rblock.splitlines():
        if len(line) < 3 or line[1] != ":":
            continue

        key = line[0]
        value = line[2:].strip()

        fields.setdefault(key, []).append(value)

    return fields

def get_device_leds(sysfs_path):
    target = os.path.realpath(sysfs_path)
    target = os.path.join(target, "device")
    target = os.path.realpath(target)
    eligible_leds = []
    leds = []

    try:
        leds = os.listdir("/sys/class/leds")
    except OSError:
        return []

    for led in leds:
        led_path = f"/sys/class/leds/{led}"
        device_link = os.path.join(led_path, "device")

        if not os.path.islink(device_link):
            continue

        device_target = os.path.realpath(device_link)

        if device_target == target:
            eligible_leds.append(led_path)

    return eligible_leds

def get_product_id(rblock):
    return (int(m.group(1), 16) if (m := re.search(r"Product=([0-9a-fA-F]+)", rblock)) else None)

def vendor_eligible(rblock):
    vendor = re.search(r"Vendor=([0-9a-fA-F]+)", rblock)
    return bool(vendor and int(vendor.group(1), 16) == ELIGIBLE_VENDID)

def is_raw_block_eligible(rblock):
    for i in EXCLUDED:
        if i in rblock:
            return False
    if not vendor_eligible(rblock):
        return False
    return get_product_id(rblock) in ELIGIBLE_PRODIDS

def get_eligible_device_info_blocks():
    inp_dev_info_blks_raw = [
        block for block in fileop("/proc/bus/input/devices").split("\n\n")
        if block.strip()
    ]
    inp_dev_info_blks = []

    for i in inp_dev_info_blks_raw:
        if not is_raw_block_eligible(i):
            continue
        fields = parse_input_device_fields(i)
        info_blk = {
            "name": fields.get("N", [""])[0].removeprefix('Name=').strip('"'),
            "sysfs": "/sys" + fields.get("S", [""])[0].removeprefix("Sysfs="),
            "id": fields.get("I", [""])[0],
            "uniq": fields.get("U", [""])[0].removeprefix("Uniq="),
            "raw": i
        }
        info_blk["leds"] = get_device_leds(info_blk["sysfs"])
        inp_dev_info_blks.append(info_blk)
    return inp_dev_info_blks

def set_lightbar_onoff(onoff, index):
    x = get_eligible_device_info_blocks()[index]['leds']
    for i in x:
        if 'global' in i:
            fileop(os.path.join(i, "brightness"), str(int(onoff)))

def get_lightbar_onoff(index):
    x = get_eligible_device_info_blocks()[index]['leds']
    for i in x:
        if 'global' in i:
            return bool(int(fileop(os.path.join(i, "brightness"))))

def get_led_triggers():
    x = get_eligible_device_info_blocks()[0]['leds'] # triggers are the same in every led
    for i in x:
        if 'global' in i:
            return fileop(os.path.join(i, "trigger")).replace("[","").replace("]","")

def set_lightbar_trigger(trig, index):
    x = get_eligible_device_info_blocks()[index]['leds']
    for i in x:
        if 'global' in i:
            fileop(os.path.join(i, "trigger"), trig)

def get_lightbar_trigger(index):
    x = get_eligible_device_info_blocks()[index]['leds']
    for i in x:
        if 'global' in i:
            triggers = fileop(os.path.join(i, "trigger"))
            for trigger in triggers.split():
                if trigger.startswith('[') and trigger.endswith(']'):
                    return trigger[1:-1]
        
def set_lightbar_color(col, index):
    x = get_eligible_device_info_blocks()[index]['leds']
    for i in x:
        if 'red' in i:
            fileop(os.path.join(i, "brightness"), str(col[0]))
        if 'green' in i:
            fileop(os.path.join(i, "brightness"), str(col[1]))
        if 'blue' in i:
            fileop(os.path.join(i, "brightness"), str(col[2]))

def get_lightbar_color(index):
    x = get_eligible_device_info_blocks()[index]['leds']
    y = [0, 0, 0]
    for i in x:
        if 'red' in i:
            y[0] = int(fileop(os.path.join(i, "brightness")).rstrip())
        if 'green' in i:
            y[1] = int(fileop(os.path.join(i, "brightness")).rstrip())
        if 'blue' in i:
            y[2] = int(fileop(os.path.join(i, "brightness")).rstrip())
    return y 

def command(cmd):
    argv = shlex.split(cmd)
    try:

        if not argv:
            return ""
        if argv[0] == "list":
            response = ""
            controllers = get_eligible_device_info_blocks()
            for index, controller in enumerate(controllers):
                response += f"{index}. {controller["name"]} ({controller["id"]} Uniq={controller["uniq"]})\n"
            return response
        elif argv[0] == "raw":
            controllers = get_eligible_device_info_blocks()
            return controllers[int(argv[1])]["raw"]
        elif argv[0] == "sysfs":
            controllers = get_eligible_device_info_blocks()
            return controllers[int(argv[1])]["sysfs"]
        elif argv[0] == "getcol":
            col = get_lightbar_color(int(argv[1]))
            return col
        elif argv[0] == "setcol":
            if len(argv) != 5:
                return "Usage: setcol <red> <green> <blue> <controller>"
            col = [int(x) for x in argv[1:4]]
            if any(x < 0 or x > 255 for x in col):
                return "RGB values must be between 0 and 255"
            set_lightbar_color(col, int(argv[4]))
            return f"Done"
        elif argv[0] == "on":
            set_lightbar_onoff(True, int(argv[1]))
            return f"Done"
        elif argv[0] == "off":
            set_lightbar_onoff(False, int(argv[1]))
            return f"Done"
        elif argv[0] == "state":
            state = get_lightbar_onoff(int(argv[1]))
            return "On" if state else "Off"
        elif argv[0] == "triggers":
            return get_led_triggers()
        elif argv[0] == "gettrig":
            trig = get_lightbar_trigger(int(argv[1]))
            return trig
        elif argv[0] == "settrig":
            set_lightbar_trigger(argv[1], int(argv[2]))
            return "Done" 
        elif argv[0] == "exit":
            sys.exit()
        else:
            return "Command not found"
    except ValueError:
        return "One or more expected number is not an number"
    except IndexError:
        return "Controller not found"
    except Exception as e:
        return "Error while processing command: "+ str(e)

class DSLBClient: # this class solely exists for clients that import it from here
    def __init__(self, server_cmd):
        self.process = subprocess.Popen(
            server_cmd,
            stdout=subprocess.PIPE,
            text=True
        )

        try:
            self.socket_path = self.process.stdout.readline().strip()

            if not self.socket_path:
                raise RuntimeError("Server did not provide a socket path")
            if self.socket_path.startswith("Error:"):
                raise RuntimeError("Server did not start succesfully:\n"+(self.socket_path.removeprefix("Error:")))
                

            self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            self.socket.connect(self.socket_path)

        except Exception:
            self.close()
            raise

    def send(self, command):
        self.socket.sendall((command + "\n").encode())

        response = b""

        while not response.endswith(b"\x04"):
            chunk = self.socket.recv(4096)

            if not chunk:
                raise ConnectionError("Server disconnected")

            response += chunk

        return response[:-1].decode()

    def close(self):
        if hasattr(self, "socket"):
            self.socket.close()

        if hasattr(self, "process") and self.process.poll() is None:
            self.process.terminate()
            self.process.wait()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

if __name__ == "__main__":
    controllers = get_eligible_device_info_blocks()
    if len(controllers) == 0:
        print("Error: No eligible controllers are connected..")
        sys.exit(1)

    if os.geteuid() != 0:
        try:
            for c in controllers:
                for l in c['leds']:
                    if not os.access(os.path.join(l,"brightness"), os.W_OK):
                        raise PermissionError()
        except PermissionError:
            print("Error: The program cannot write to one or more controllers's LEDs. Please create some udev rules, or run the program as root (not recommended, and socket mode will not work by default).")
            sys.exit(1)

    if len(sys.argv) > 1 and sys.argv[1].startswith("socket"):
        if os.geteuid() == 0 and not sys.argv[1] == "socket-force-override-root-security":
            print("Error: will not enter socket mode as root, use socket-force-override-root-security if you really want to")
            sys.exit(1)
        parent_pid = os.getppid()
        socket_path = os.path.join(
            f"/tmp/.dslbctl-{secrets.token_hex(4)}.sock"
        )
        
        print(socket_path, flush=True)
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            s.bind(socket_path)
            os.chmod(socket_path, 0o600)
            s.listen()
            while True:
                conn, addr = s.accept()

                pid, uid, gid = struct.unpack(
                    "3i",
                    conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
                )

                if pid != parent_pid:
                    conn.close()
                    continue

                with conn:
                    conn.settimeout(5)
                    reader = conn.makefile("r")

                    try:
                        while True:
                            data = reader.readline(4097)

                            if not data:
                                break

                            data = data.rstrip("\n")

                            if len(data) > 4096:
                                conn.sendall(b"Command too long\n\x04")
                                continue

                            if data == "exit":
                                break

                            result = str(command(data))
                            conn.sendall(result.encode() + b"\x04")

                    except socket.timeout:
                        pass
        finally:
            s.close()
            if os.path.exists(socket_path):
                os.unlink(socket_path)
    if sys.stdin.isatty():
        print("Welcome to the DualShock Light Bar Control Utility!")
    while True:
        try:
            cmd = input("dslbctl > " if sys.stdin.isatty() else "")
            print(command(cmd))
        except EOFError:
            sys.exit()
        except KeyboardInterrupt:
            sys.exit()
