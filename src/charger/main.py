import time
import requests
from smbus2 import SMBus
import serial
import threading

payment_url = "http://127.0.0.1:8080"
frontend_url = "http://127.0.0.1:9090"

# Western controller states
map = {
    'a03030':'FAULT',
    'a03131':'A',
    'a03132':'A',
    'a03133':'B',
    'a03134':'B',
    'a03135':'C',
    'a03136':'C',
    'a03137':'D',
    'a03138':'D',
    'a03139':'E',
    'a0313a':'F',
}

i2c_bus = SMBus(1)
i2c_address = 0x08

previous_state = None
current_state = None

ser = serial.Serial('/dev/ttyUSB0', 115200, timeout=1)

lastCarState = ""

def ParseData(carState):
    global current_state, lastCarState

    lastCarState = carState

    # A > B
    if current_state == "Disconnected":
        if carState == "B":
            ChangeState("Payment")
            return "Payment"

    if current_state == "ChargingPaused":
        # B > A (Car was already charging but was unlocked and disconnected)
        if carState == "A":
            # Done charging
            ChangeState("ChargingDone")
            return "ChargingDone"
        # B > C (Car was unlocked and then locked)
        if carState == "C":
            ChangeState("Charging")
            return "Charging"

    if current_state == "Charging":
        # C > B (Car was unlocked)
        if carState == "B":
            ChangeState("ChargingPaused")
            return "ChargingPaused"
        # C > A (Charging done)
        if carState == "A":
            ChangeState("ChargingDone")
            return "ChargingDone"

    if current_state == "Payment":
        # B > C (Payment was ok and is now charging)
        if carState == "C":
            # Car is now charging (payment was done)
            ChangeState("Charging")
            return "Charging"

        # B > A (Car was connected and disconnected)
        if carState == "A":
            # Done payment
            ChangeState("Disconnected")
            return "Disconnected"

    if carState == "E":
        ChangeState("Error")
        return "Error"

    if carState == "F":
        ChangeState("Error")
        return "Error"
    return True


def ReadSerial():
    while True:
        try:
            line = ser.readline()
            if line.hex():
                hex = line.hex()

                status = []
                message = ""
                for i in range(0, len(hex) - 1, 2):
                    if hex[i:i + 2] == "00":
                        # status.append(message)
                        # Validate message and append it
                        if message.lower() in map:
                            # Change this to map
                            status.append(map[message.lower()])
                        message = ""
                    else:
                        message += hex[i:i + 2]
                try:
                    print(status[-1])
                    ParseData(status[-1])
                except Exception as e:
                    print("Error: Couldn't read data block (this happens when data block is empty)")

        except Exception as e:
            # Should set to error state
            print("Error ReadSerial:")
            print(e)

def ChangeState(new_state):
    global current_state, previous_state

    if new_state != current_state:
        # Validate state changes and check if next state matches the current state action
        previous_state = current_state
        current_state = new_state
        # Run state machine
        State()
        return

def ChangeFrontend(stage):
    try:
        requests.post(frontend_url + "/", json={"status": {"code": "ok","message": ""},"stage": stage,"data": []})
    except Exception as e:
        print("Error: Can't change frontend")
        print(e)
    return stage


def State():
    global current_state, payment_url, payment_url, stopPin, stopPin, resetPin

    def Disconnected():
        ChangeFrontend("car_disconnected")
        try:
            # Set stop charging
            i2c_bus.write_byte(i2c_address, 2)
            time.sleep(2)
            i2c_bus.write_byte(i2c_address, 2)

            print("Connect your car")
        except Exception as e:
            print(e)
        return "Disconnected"

    def Payment():
        # Set stop charging just to make sure
        paymentState = False
        print(" - Payment - ")
        ChangeFrontend("payment")
        try:
            payment = requests.post(payment_url + "/api/transaction", json={"amount": "000000000001", "currency": "978"})
            payment_data = payment.json()
            # Change this line for payment!
            if payment_data['Result'] == "OK":
                paymentState = True
                print("Payment successful")
                ChangeFrontend("payment_successful")
            else:
                paymentState = False
                print("Payment failed")
                ChangeFrontend("payment_error")
            # If payment is ok...
        except Exception as e:
            print("Error payment: ")
            print(e)

        # Check if payment is ok, and try to start charging
        try:
            # Try twice
            if paymentState == True:
                # Payment is successful
                i2c_bus.write_byte(i2c_address, 1)
                time.sleep(2)
                i2c_bus.write_byte(i2c_address, 1)
                time.sleep(1)
            else:
                # Payment failed
                i2c_bus.write_byte(i2c_address, 2)
                time.sleep(2)
                i2c_bus.write_byte(i2c_address, 2)
        except Exception as e:
            # Refund the money!
            payment = requests.post(payment_url + "/api/capture",json={"amount": "000000000001", "currency": "978"})
            # put to error state
            # ChangeState("Error")

        return "Ready"

    def Charging():
        print(" - Charging - ")
        ChangeFrontend("charging")
        return "Charging"

    def ChargingPaused():
        print(" - Charging Paused - ")
        ChangeFrontend("car_connected")
        return "ChargingPaused"

    def ChargingDone():
        # First stop charging command in i2c to block the port
        try:
            i2c_bus.write_byte(i2c_address, 2)
            time.sleep(2)
            i2c_bus.write_byte(i2c_address, 2)
            print(" - Charging done - ")
        except Exception as e:
            print("Error: Can't stop charging")
            print(e)

        ChangeFrontend("invoice")

        # Capture
        try:
            print("Payment capture")
            payment = requests.post(payment_url + "/api/capture",json={"amount": "000000000001", "currency": "978"})
            print("Payment capture done")
        except Exception as e:
            print("Error: Can't make capture!")
            print(e)

        # Change state to payment or disconnected
        time.sleep(10)
        if lastCarState == "A":
            ChangeState("Disconnected")
        elif lastCarState == "B":
            ChangeState("Payment")
        return "Done"

    def Error():
        # Show error screen
        return "Error"


    # States
    state_array = {
        'Disconnected': Disconnected,
        'Payment': Payment,
        'Charging': Charging,
        'ChargingPaused': ChargingPaused,
        'ChargingDone': ChargingDone,
        'Error': Error
    }

    # Check if function exist
    if state_array.get(current_state):
        state_array[current_state]()
    else:
        print("Unknown function")


cardInit = False

def InitCard():
    payment_init = False

    print("- Card reader init -")
    print("This might take a while, so be patient!")
    # Init
    while not payment_init:
        try:
            print("Sending request for init to card reader...")
            init_pay = requests.post(payment_url + "/api/init", json={"serialport":"/dev/payment","vmserial":" 275180700182","vmversion":"00.00.01"})
            init_pay_data = init_pay.json()
            if init_pay_data['Result'] == "OK":
                payment_init = True
        except Exception as e:
            print("Error initig card reader")
            print(e)
            print("Trying again...")

    payment_params = False
    while not payment_params:
        try:
            # Parameters
            print("Seting communication parameters for card reader")
            param_pay = requests.post(payment_url + "/api/setcomm", json={"authip": "80.66.102.38","authport": 4110,"tmsip": "80.66.102.38","tmsport": 4110})
            param_pay_data = param_pay.json()
            if param_pay_data['Result'] == "OK":
                payment_params = True
        except Exception as e:
            print("Error seting payment params")
            print(e)
            print("Trying again...")

if __name__ == '__main__':

    InitCard()
    
    # Change state to disconnected
    ChangeState('Disconnected')

    readData = threading.Thread(target=ReadSerial)
    try:
        readData.start()
    except Exception as e:
        print("Error")
        print(e)
        readData.start()