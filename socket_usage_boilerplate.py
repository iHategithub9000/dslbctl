import dslbctl
import sys
import time

SERVER_COMMAND = [
    sys.executable,
    "dslbctl.py",
    "socket-force-override-root-security"
]

def main(client):
    #result = client.send("list")
    #print(result)


if __name__ == "__main__":
    try:
        with dslbctl.DSLBClient(SERVER_COMMAND) as client:
            main(client)

    except KeyboardInterrupt:
        pass

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
