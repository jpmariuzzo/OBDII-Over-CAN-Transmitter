import random
import obd


#Random OBDII values

#Motor RPM
rpm_raw = 4 * random.randint(3000, 5000)
rpm_value_a = rpm_raw >> 8
rpm_value_b = rpm_raw & 0xFF

#print("rpm_value_a: ", rpm_value_a)
#print("rpm_value_b: ", rpm_value_b)

#Vehicle speed
vehicle_speed = random.randint(20, 120)

#Fuel level
fuel_level = random.randint(26, 255)
#print(f"Fuel level: {((100*fuel_level)/255):.1f}%")

#Motor temperature
motor_temp = 40+random.randint(50, 200)

#Transmission temperature
transmission_temp = 40+random.randint(50, 150)

def dtc_to_hex(dtc):
    system = {
        'P': 0b00,  # Powertrain
        'C': 0b01,  # Chassis
        'B': 0b10,  # Body
        'U': 0b11   # Network
    }

    hex_bin = (
            system[dtc[0]] << 14 |
            int(dtc[1], 16) << 12 |
            int(dtc[2], 16) << 8 |
            int(dtc[3], 16) << 4 |
            int(dtc[4], 16)
            )

    byte1 = (hex_bin>>8) & 0xFF
    byte2 = hex_bin & 0xFF

    return [byte1, byte2]




#Hardcoded OBDII ECUs
ECUs = {
    0x7E0: {
        0x01: {
            0x05: [motor_temp],
            0x0C: [rpm_value_a, rpm_value_b],
            0x0D: [vehicle_speed],
            0x21: None,
            0x2F: [fuel_level]
        },

        0x02:{
            0x05: [motor_temp]
        },

        0x03:   [byte for dtc in ['P0300', 'P0128', 'P0130', 'P0500', 'U0140', 'U0101', 'U0121'] for byte in dtc_to_hex(dtc)], # 2 for loops

        0x04: None,

        0x09: {
            0x02: list("STLDWHVP885VEY6FM".encode("ascii")),
            0x0A: list("Engine Control Module".encode("ascii"))
        }
    },
    0x7E1:{
        0x01:{
            0x05: [transmission_temp]
        },

        0x03:   [byte for dtc in ['U0101', 'U0121'] for byte in dtc_to_hex(dtc)],

        0x09: {
            0x02: list("STLDWHVP885VEY6FM".encode("ascii")),
            0x0A: list("Transm Ctrl Module".encode("ascii"))
        }
    }
}