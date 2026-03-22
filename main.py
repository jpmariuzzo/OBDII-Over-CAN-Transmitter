import threading
import time

import can
import hc_ecus
import isotp


#filters = [
    #Requests
 #   {"can_id": 0x7DF, "can_mask": 0x7FF, "extended": False},
 #   {"can_id": 0x7E0, "can_mask": 0x7F8, "extended": False}, #Considers requests from 0x7E0 to 0x7E7 OBDII-CAN ID Slots

    #Responses
  #  {"can_id": 0x7E8, "can_mask": 0x7F8, "extended": False} #Considers responses from 0x7E8 to 0x7EF OBDII-CAN ID Slots
#]

bus = can.interface.Bus(
    interface='socketcan',
    channel='can0',
    bitrate=500000
)

def client(can_id=0x7E0, request=[0x02, 0x09, 0x02, 0x00, 0x00, 0x00, 0x00, 0x00]):
    bus_client = can.interface.Bus(
        interface='socketcan',
        channel='can0',
        bitrate=500000
    )

    msg_client = can.Message(
        arbitration_id=can_id,
        data=request,
        is_extended_id=False
    )
    bus_client.send(msg_client)
    print("Tester Tx: ", msg_client)

    answer = bus_client.recv(timeout=3)
    high_nibble = (answer.data[0] & 0xF0) >> 4
    low_nibble = answer.data[0] & 0x0F

    if high_nibble == 0x0:
        #Single frame
        print(f"Tester Rx: {answer}")

    elif high_nibble == 0x1:
        #First frame - ISO TP payload

        ff = answer.data[0]
        payload_len = answer.data[1]
        mode = answer.data[2]
        pid = answer.data[3]
        buffer = answer.data[4:]

        flow_control = can.Message(
            arbitration_id=can_id,
            data=[0x30, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00],
            is_extended_id=False
        )
        bus_client.send(flow_control)

        # Consecutive frame - ISO TP payload
        while len(buffer) < payload_len:
            cf = bus_client.recv(timeout=3)
            cf_high_nibble = (cf.data[0] & 0xF0) >> 4
            if cf_high_nibble == 0x2:
                buffer += cf.data[1:]

        message = [
            ff,
            payload_len,
            mode,
            pid,
            buffer
        ]

        print(f"Tester Rx: {message}")

    else:
        print("No answer from ECU.")


threading.Thread(target=client, daemon=True).start()

MODES_WITH_PID = {0x01, 0x02, 0x09}
bus_ecu_open = True
while bus_ecu_open:
    msg = bus.recv()

    can_id = msg.arbitration_id
    obd_len = msg.data[0]
    obd_mode = msg.data[1]

    if obd_mode in MODES_WITH_PID:
        obd_pid = msg.data[2]
        obd_data = msg.data[3:obd_len+1]
    else:
        obd_pid = None
        obd_data = msg.data[2:obd_len+1]
    #Single frame message
    def send_single_frame_PID(bus, can_id, obd_mode, obd_pid, ecu_data):
        # Single frame
        obd2_frame = [
            (1 + 1 + len(ecu_data)),  # lenght
            (0x40 | obd_mode),  # obd mode + 0x40
            obd_pid,  # obd pid
            *ecu_data,
            *([0x00] * (5 - len(ecu_data)))
        ]

        can_response = can.Message(
            arbitration_id=can_id + 0x08,
            data=obd2_frame,
            is_extended_id=False
        )
        try:
            bus.send(can_response)
            print(f"Message sent on {bus.channel_info}\n")
            print("ECU Tx: ", can_response )
        except can.CanError:
            print("Message NOT sent")

    def send_isotp_frame(bus, can_id, obd_mode, obd_pid, ecu_data):
        # ISO-TP multi-frame
        print("ISO-TP not implemented.")
        obd2_frame = [
            (obd_mode + 0x40),
            len(ecu_data) // 2,
            *ecu_data  # ecu_data in this case is a list of DTCs in hex
        ]

        address = isotp.Address(
            addressing_mode=isotp.AddressingMode.Normal_11bits,  # Addressing mode used on OBDII, 11 bits = 0x000
            txid=can_id,
            rxid=can_id + 0x08
        )
        stack = isotp.CanStack(
            bus=bus,
            address=address
        )

        stack.send(bytes(obd2_frame))

        while stack.transmitting():
            stack.process()
            time.sleep(stack.sleep_time())

    #Message for Mode 03
    def send_mode03_frame(bus, can_id, obd_mode, ecu_data):
        obd2_frame = [
            (obd_mode+0x40),
            len(ecu_data)//2,
            *ecu_data  #ecu_data in this case is a list of DTCs in hex
        ]

        address = isotp.Address(
            addressing_mode=isotp.AddressingMode.Normal_11bits,  # Addressing mode used on OBDII, 11 bits = 0x000
            txid=can_id,
            rxid=can_id + 0x08
        )
        stack = isotp.CanStack(
            bus=bus,
            address=address
        )

        stack.send(bytes(obd2_frame))

        while stack.transmitting():
            stack.process()
            time.sleep(stack.sleep_time())


    # ECU ERROR FRAME - Service not supported
    def send_mode_not_supported(bus, can_id, obd_mode):
        obd2_frame = [
            (3), # Lenght
            (0x7F), # Negative response
            (obd_mode), # obd mode
            (0x11), # Service not supported
            *([0x00] * (4))
        ]

        can_response = can.Message(
            arbitration_id=can_id + 0x08,
            data=obd2_frame,
            is_extended_id=False
        )
        try:
            bus.send(can_response)
            print(f"Message sent on {bus.channel_info}\n")
            print("ECU Tx: ", can_response)
        except can.CanError:
            print("Message NOT sent")

    #ECU ERROR FRAME - SubFunction Not Supported
    def send_pid_not_supported(bus, can_id, obd_mode):
        obd2_frame = [
            (3), # Lenght
            (0x7F), # Negative response
            (obd_mode), # obd mode
            (0x12), # SubFunction Not Supported
            *([0x00] * (4))
        ]

        can_response = can.Message(
            arbitration_id=can_id + 0x08,
            data=obd2_frame,
            is_extended_id=False
        )
        try:
            bus.send(can_response)
            print(f"Message sent on {bus.channel_info}\n")
            print("ECU Tx: ", can_response)
        except can.CanError:
            print("Message NOT sent")

    # ECU ERROR FRAME - Wrong lenght
    def send_wrong_lenght(bus, can_id, obd_mode):
        obd2_frame = [
            (3), # Lenght
            (0x7F), # Negative response
            (obd_mode), # obd mode
            (0x13), # Wrong lenght
            *([0x00] * (4))
        ]

        can_response = can.Message(
            arbitration_id=can_id + 0x08,
            data=obd2_frame,
            is_extended_id=False
        )
        try:
            bus.send(can_response)
            print(f"Message sent on {bus.channel_info}\n")
            print("ECU Tx: ", can_response)
        except can.CanError:
            print("Message NOT sent")


    #Request for broadcast
    if can_id == 0x7DF:
        for ecu_id in hc_ecus.ECUs:
            if obd_mode in hc_ecus.ECUs.get(ecu_id, {}):
                if obd_mode == 0x03:
                    ecu_data = hc_ecus.ECUs[ecu_id][obd_mode]
                    send_mode03_frame(bus, ecu_id, obd_mode, ecu_data)
                    continue
                else:
                    continue
                if obd_pid in hc_ecus.ECUs.get(ecu_id, {}).get(obd_mode, {}):
                    ecu_data = hc_ecus.ECUs[ecu_id][obd_mode][obd_pid]
                    if ecu_data == None:         #If PID content is absent
                        send_pid_not_supported(bus, can_id, obd_mode)
                        print(f"PID {hex(obd_pid)} Not Supported for ECU {hex(ecu_id+0x08)}")
                    else:
                        if len(ecu_data) > 5:
                            send_isotp_frame(bus, can_id, obd_mode, obd_pid, ecu_data)
                            continue
                        else:
                            send_single_frame_PID(bus, ecu_id, obd_mode, obd_pid, ecu_data)

                else:
                    send_pid_not_supported(bus, ecu_id, obd_mode)
                    print(f"PID Not Supported for ECU {hex(ecu_id+0x08)}")

            else:
                send_mode_not_supported(bus, ecu_id, obd_mode)
                print(f"Mode {hex(obd_mode)} not supported for ECU {hex(ecu_id+0x08)}")
        else:
            print(f"Absent Mode for ECU {hex(ecu_id+0x08)}")

    #Request specific ECU
    elif can_id in hc_ecus.ECUs:
        if obd_mode in hc_ecus.ECUs.get(can_id, {}):
            if obd_mode == 0x03:
                ecu_data = hc_ecus.ECUs[can_id][obd_mode]
                send_mode03_frame(bus, can_id, obd_mode, ecu_data)
                continue
            else:
                if obd_pid in hc_ecus.ECUs.get(can_id, {}).get(obd_mode, {}):
                    ecu_data = hc_ecus.ECUs[can_id][obd_mode][obd_pid]
                    if ecu_data == None:  # If PID content is absent
                        send_pid_not_supported(bus, can_id, obd_mode)
                        print(f"PID {hex(obd_pid)} Not Supported for ECU {hex(can_id+0x08)}")
                    else:
                        if len(ecu_data) > 5: # Can also be measured by data lenght byte
                            send_isotp_frame(bus, can_id, obd_mode, obd_pid, ecu_data)
                            continue
                        else:
                            send_single_frame_PID(bus, can_id, obd_mode, obd_pid, ecu_data)

                else:
                    send_pid_not_supported(bus, can_id, obd_mode)
                    print(f"PID {hex(obd_pid)} Not Supported for ECU {hex(can_id+0x08)}")

        else:
            send_mode_not_supported(bus, can_id, obd_mode)
            print(f"Mode {hex(obd_mode)} not supported for ECU {hex(can_id+0x08)}")


