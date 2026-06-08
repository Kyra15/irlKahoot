import asyncio
import argparse
import sys
from bleak import BleakScanner, BleakClient
from bleak.backends.characteristic import BleakGATTCharacteristic

SERVICE_UUID       = "19B10010-E8F2-537E-4F6C-D104768A1214"
BUTTON_CHAR_UUID   = "19B10012-E8F2-537E-4F6C-D104768A1214"
RESPONSE_CHAR_UUID = "A001"
DEVICE_NAME        = "ButtonTesting"

BUTTON_MAP = {
    6: "🟡 Yellow", #2
    7: "🔴 Red", #0
    8: "🟢 Green", #3
    9: "🔵 Blue", #1
}


async def find_device(timeout: float = 10.0) -> str | None:
    print(f"\nScanning for '{DEVICE_NAME}' ({timeout:.0f} s)")
    device = await BleakScanner.find_device_by_name(DEVICE_NAME, timeout=timeout)
    if device:
        print(f"Found: {device.name}  [{device.address}]")
        return device.address

    print(f"'{DEVICE_NAME}' not found.")


async def send_go(client: BleakClient) -> None:
    payload = (1).to_bytes(4, "little")

    # ok so with this new set up i don't need to send any "go" i just need to receive

    # try:
    #     
    #     await client.write_gatt_char(
    #         RESPONSE_CHAR_UUID,
    #         payload,
    #         response=True,
    #     )
    #     print("Sent GO (value=1, 4-byte int, with-response) → Arduino listening")
    # except Exception as e:
    #     print(f"4-byte write failed ({e}), retrying with 2 bytes …")
    #     await client.write_gatt_char(
    #         RESPONSE_CHAR_UUID,
    #         (1).to_bytes(2, "little"),
    #         response=True,
    #     )
    #     print("Sent GO (value=1, 2-byte int, with-response)")

async def receive_btn(client: BleakClient) -> None:
    payload = (1).to_bytes(4, "little")
    try:     
        await client.write_gatt_char(
            RESPONSE_CHAR_UUID,
            payload,
            response=True,
        )
    except Exception as e:
        print(f"4-byte write failed ({e})")


def button_callback(_: BleakGATTCharacteristic, data: bytearray) -> None:
    value = int.from_bytes(data, "little")
    label = BUTTON_MAP.get(value, f"Unknown ({value})")
    print(f"\nButton pressed → {label}  (raw: {data.hex()})")


def response_callback(_: BleakGATTCharacteristic, data: bytearray) -> None:
    value = int.from_bytes(data, "little")
    print(f"responseCharacteristic notify {value}")


async def run(args) -> None:
    address = args.address or await find_device(args.scan_timeout)
    if not address:
        print("No device to connect to.")
        return

    print(f"\nConnecting to {address}")
    async with BleakClient(address, timeout=15.0) as client:
        print(f"Connected!  MTU = {client.mtu_size} bytes")

        service = client.services.get_service(SERVICE_UUID)
        if service is None:
            print(f"\nService {SERVICE_UUID} not found.")
            print("\n Services found on device:")
            for svc in client.services:
                print(f"{svc.uuid}")
            return

        # sub to both characteristics
        await client.start_notify(BUTTON_CHAR_UUID, button_callback)
        print(f"subscribed to buttonCharacteristic")

        await client.start_notify(RESPONSE_CHAR_UUID, response_callback)
        print(f"subscribed to responseCharacteristic")

        print("\nMonitoring - Press Ctrl-C to quit.\n")
        print("─" * 55)

        try:
            while True:
                await asyncio.sleep(1)
        except (KeyboardInterrupt, asyncio.CancelledError, EOFError):
            print("\nStopped")

        await client.stop_notify(BUTTON_CHAR_UUID)
        await client.stop_notify(RESPONSE_CHAR_UUID)


def main():
    parser = argparse.ArgumentParser(description="Monitor the ButtonTesting Arduino over BLE.")
    parser.add_argument("--address", "-a", help="Connect directly to this address (skip scan).")
    parser.add_argument("--scan-timeout", "-t", type=float, default=10.0, metavar="SEC")
    args = parser.parse_args()

    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()