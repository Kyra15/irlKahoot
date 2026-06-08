#include <ArduinoBLE.h>
// ok so this works on the arduino ide so ignore this error for now its not important

const int yButtonPin = 2;
const int rButtonPin = 3;
const int gButtonPin = 4;
const int bButtonPin = 5;

bool commandActive = false;
// bool pressed = false;   
// unsigned long commandStartTime = 0;
// const unsigned long COMMAND_DURATION = 5000;

BLEService buttonService("19B10010-E8F2-537E-4F6C-D104768A1214");
BLEIntCharacteristic responseCharacteristic("A001", BLERead | BLENotify | BLEWrite);
BLEByteCharacteristic buttonCharacteristic("19B10012-E8F2-537E-4F6C-D104768A1214", BLERead | BLENotify);

void setup() {
  // put your setup code here, to run once:
  Serial.begin(9600);
  while (!Serial);

  pinMode(yButtonPin, INPUT_PULLUP);
  pinMode(rButtonPin, INPUT_PULLUP);
  pinMode(gButtonPin, INPUT_PULLUP);
  pinMode(bButtonPin, INPUT_PULLUP);

  if (!BLE.begin()) {
    Serial.println("starting ble failed");

    while (1);
  }

  BLE.setLocalName("ButtonTesting");
  BLE.setDeviceName("ButtonTesting");
  BLE.setAdvertisedService(buttonService);
  buttonService.addCharacteristic(buttonCharacteristic);
  buttonService.addCharacteristic(responseCharacteristic);

  buttonCharacteristic.writeValue((byte)HIGH);
  responseCharacteristic.writeValue(0);

  BLE.addService(buttonService);

  BLE.advertise();
  Serial.println("device active, waiting for connection");
}


void loop() {
  // put your main code here, to run repeatedly:

  BLEDevice central = BLE.central();
  
  if (central) {

    BLE.poll();

    // basically look if there was a change in any of the buttons and emit a package that signals its been changed as well as 6789 for color
    char ybuttonValue = digitalRead(yButtonPin);
    char rbuttonValue = digitalRead(rButtonPin);
    char gbuttonValue = digitalRead(gButtonPin);
    char bbuttonValue = digitalRead(bButtonPin);

    if (ybuttonValue == LOW) {
      buttonCharacteristic.writeValue((byte)6);
      Serial.println(6);
    } else if (rbuttonValue == LOW) {
      buttonCharacteristic.writeValue((byte)7);
      Serial.println(7);
    } else if (gbuttonValue == LOW) {
      buttonCharacteristic.writeValue((byte)8);
      Serial.println(8);
    } else if (bbuttonValue == LOW) {
      buttonCharacteristic.writeValue((byte)9);
      Serial.println(9);
    }

  }

}
