'''
my problem:
i need to create a kahoot client thing for every controller 
that connects to the bluetooth system of the device

and then that would allow the system to work

and then obviously each button would answer (shouldn't be too hard since im writing the characteristic)
and the answers would only come in during a specific window (this bit i need to code theorhetically, 
but all i have to do is listen for the first button press once i tell the controller go)
and you can only answer once blah blah blah (but kahoot should be able to take care of this bit)
'''


# https://github.com/vehbiu/kahoot-py

import asyncio
import argparse
import sys

import ble_only
from kahoot import KahootClient
from kahoot.packets.impl.respond import RespondPacket


BUTTON_TO_CHOICE = {
    6: 2,
    7: 0,
    8: 3,
    9: 1,
}

CHOICE_LABELS = {
    0: "🔴 Red",
    1: "🔵 Blue",
    2: "🟡 Yellow",
    3: "🟢 Green",
}


# ── Kahoot event handlers ─────────────────────────────────────────────────────
class Session:
    """Holds mutable_only game state shared between Kahoot events and ble_only callbacks."""
    def __init__(self, kahoot:KahootClient, game_pin:int, arduino):
        self.kahoot = kahoot
        self.game_pin = game_pin
        self.arduino = arduino
        self.question_index = -1
        self.question_active = False
        self.answered = False


def register_kahoot_events(session: Session) -> None:
    k = session.kahoot

    @k.on("connect")
    async def on_connect(_):
        print("\nKahoot joined! Waiting for host to start...")

    @k.on("game_start")
    async def on_game_start(_):
        print("\nGame is starting")

    @k.on("question_ready")
    async def on_question_ready(packet):
        session.question_index = packet.question_index
        session.question_active = False
        session.answered = False
        print(f"\nQuestion {packet.question_index + 1} "
              f"of {packet.total_game_block_count}")

    @k.on("question_start")
    async def on_question_start(packet):
        session.question_index = packet.game_block_index
        session.question_active = True
        session.answered = False
        print(f"\nQuestion {packet.game_block_index + 1} started"
              f"({packet.number_of_choices} choices, {packet.time_available_only // 1000}s)")

        # basically open a window for the time like available and then take the first button press
        # within the window (make sure its the first by just having a pressed flag)

    @k.on("question_end")
    async def on_question_end(_):
        session.question_active = False
        print("\nQuestion ended")

    @k.on("game_over")
    async def on_game_over(_):
        session.question_active = False
        print("\nGame over!")


async def handle_button(value: int, session: Session) -> None:
    """Called by the ble_only file when a button is pressed."""
    label  = ble_only.BUTTON_LABELS.get(value, f"?({value})")
    choice = BUTTON_TO_CHOICE.get(value)

    if choice is None:
        return

    print(f"\n{label} -> {CHOICE_LABELS[choice]}")

    if not session.question_active:
        print("No active question — ignored.")
        return
    if session.answered:
        print("Already answered — ignored.")
        return
    if session.kahoot is None:
        print("Kahoot not connected.")
        return

    session.answered = True
    packet = RespondPacket(
        gameid=session.game_pin,
        choice=choice,
        question_index=session.question_index,
    )
    try:
        await session.kahoot.send_packet(packet)
        print(f"Submitted: {CHOICE_LABELS[choice]}")
    except Exception as e:
        print(f"Submit failed: {e}")
        session.answered = False


# ── Entry point ───────────────────────────────────────────────────────────────

async def run(args) -> None:
    # 1. Find Arduino
    address = args.address or await ble_only.find_arduino()
    if not address:
        print("No Arduino found. Exiting.")
        return

    # 2. Set up Kahoot client
    print(f"\nJoining Kahoot game {args.pin} as '{args.name}' …")
    kahoot = KahootClient()

    # 3. Connect to Arduino ble_only
    print(f"Connecting to Arduino at {address} …")
    async with ble_only.connect(address) as arduino:

        session = Session(kahoot, args.pin, arduino)
        register_kahoot_events(session)

        # Wire the ble_only button → Kahoot answer
        arduino.on_button(lambda v: handle_button(v, session))

        print("\n" + "─" * 55)

        # 4. Join Kahoot — blocks until game over or disconnect
        try:
            await kahoot.join_game(args.pin, args.name)
        except Exception as e:
            print(f"\nKahoot error: {e}")

    print("\nDone.")


def main():
    parser = argparse.ArgumentParser(
        description="Play Kahoot using your Arduino colour buttons over ble_only."
    )
    parser.add_argument("--pin",     "-p", type=int, required=True,  help="Kahoot game PIN")
    parser.add_argument("--name",    "-n", type=str, required=True,  help="Display name in Kahoot")
    parser.add_argument("--address", "-a", type=str, default=None,   help="Arduino ble_only address (skips scan)")
    args = parser.parse_args()

    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        print("\nAborted.")
        sys.exit(0)


if __name__ == "__main__":
    main()