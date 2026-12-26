import dslbctl
import sys
import time

SERVER_COMMAND = [
	sys.executable,
	"dslbctl.py",
	"socket-force-override-root-security"
]

def main(client):
	controllers = client.send("list").splitlines()
	amount = len(controllers)

	colors = [
		(255, 0, 0),	  # Red
		(255, 127, 0),	# Orange
		(255, 255, 0),	# Yellow
		(0, 255, 0),	  # Green
		(0, 0, 255),	  # Blue
		(127, 0, 255),	# Purple
	]

	steps = 30
	delay = 0.02

	while True:
		for index in range(len(colors)):
			start = colors[index]
			end = colors[(index + 1) % len(colors)]

			for step in range(steps):
				t = step / steps

				r = int(start[0] + (end[0] - start[0]) * t)
				g = int(start[1] + (end[1] - start[1]) * t)
				b = int(start[2] + (end[2] - start[2]) * t)

				for i in range(amount):
					cmd = f"setcol {r} {g} {b} {i}"

					print("> "+cmd)
					resp = client.send(cmd)
					print("< "+resp)


				time.sleep(delay)


if __name__ == "__main__":
	try:
		with dslbctl.DSLBClient(SERVER_COMMAND) as client:
			main(client)

	except KeyboardInterrupt:
		pass

	except Exception as e:
		print(f"Error: {e}", file=sys.stderr)
		sys.exit(1)