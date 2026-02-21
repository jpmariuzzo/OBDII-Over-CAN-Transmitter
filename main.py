import can
import random


#filters = [
    #Requests
 #   {"can_id": 0x7DF, "can_mask": 0x7FF, "extended": False},
 #   {"can_id": 0x7E0, "can_mask": 0x7F8, "extended": False}, #Considers requests from 0x7E0 to 0x7E7 OBDII-CAN ID Slots

    #Responses
  #  {"can_id": 0x7E8, "can_mask": 0x7F8, "extended": False} #Considers responses from 0x7E8 to 0x7EF OBDII-CAN ID Slots
#]

bus = can.interface.Bus(
    channel='can0',
    interface='socketcan',
 #   can_filters=filters,
    bitrate=250000
)
while True:
    msg = bus.recv()

    can_id = msg.arbitration_id
    obd_len = msg.data[0]
    obd_mode = msg.data[1]
    MODES_WITH_PID = {0x01, 0x02, 0x09}
    if obd_mode in MODES_WITH_PID:
        obd_pid = msg.data[2]
        obd_data = msg.data[3:obd_len+1]
    else:
        obd_pid = None
        obd_data = msg.data[2:obd_len+1]

    #Random OBDII values
    rpm_raw = 4 * random.randint(3000, 5000)
    rpm_value_a = rpm_raw >> 8
    rpm_value_b = rpm_raw & 0xFF

    motor_temp = 40+random.randint(50, 200)
    transmission_temp = 40+random.randint(50, 150)

    def send_single_frame(bus, can_id, obd_mode, obd_pid, ecu_data):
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
            print(f"Message sent on {bus.channel_info}")
        except can.CanError:
            print("Message NOT sent")

    def send_isotp_frame(bus, can_id, obd_mode, obd_pid, ecu_data):
        # ISO-TP multi-frame
        print("ISO-TP not implemented.")

    #Hardcoded OBDII ECUs
    ECUs = {
        0x7E0: {
            0x01: {
                0x0C: [rpm_value_a, rpm_value_b],
                0x05: [motor_temp]
            },
            0x09: {
                0x02: list("STLDWHVP885VEY6FM".encode("ascii")),
                0x0A: list("Engine Control Module".encode("ascii"))
            }
        },
        0x7E1:{
            0x01:{
                0x05: [transmission_temp]
            },
            0x09: {
                0x02: list("STLDWHVP885VEY6FM".encode("ascii")),
                0x0A: list("Transm Ctrl Module".encode("ascii"))
            }
        }
    }

    #Request for broadcast
    if can_id == 0x7DF:
        for ecu_id in ECUs:
            if obd_mode in ECUs.get(ecu_id, {}):
                if obd_pid in ECUs.get(ecu_id, {}).get(obd_mode, {}):
                    ecu_data = ECUs[ecu_id][obd_mode][obd_pid]
                    if len(ecu_data) > 5:
                        send_isotp_frame(bus, can_id, obd_mode, obd_pid, ecu_data)
                        continue
                    else:
                        send_single_frame(bus, ecu_id, obd_mode, obd_pid, ecu_data)

                else:
                    print(f"Absent PID for ECU {hex(ecu_id)}")
            else:
                print(f"Absent Mode for ECU {hex(ecu_id)}")

    #Request specific ECU
    elif can_id in ECUs:
        if obd_mode in ECUs.get(can_id, {}):
            if obd_pid in ECUs.get(can_id, {}).get(obd_mode, {}):
                ecu_data = ECUs[can_id][obd_mode][obd_pid]
                if len(ecu_data) > 5:
                    send_isotp_frame(bus, can_id, obd_mode, obd_pid, ecu_data)
                    continue
                else:
                    send_single_frame(bus, can_id, obd_mode, obd_pid, ecu_data)



            else:
                print(f"Absent PID for ECU {hex(can_id)}")
        else:
            print(f"Absent Mode for ECU {hex(can_id)}")
    else:
        print(f"Absent ECU {hex(can_id)}")
#

