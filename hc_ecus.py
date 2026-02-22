import random

#Random OBDII values

#Motor RPM
rpm_raw = 4 * random.randint(3000, 5000)
rpm_value_a = rpm_raw >> 8
rpm_value_b = rpm_raw & 0xFF

print("rpm_value_a: ", rpm_value_a)
print("rpm_value_b: ", rpm_value_b)

#Vehicle speed
vehicle_speed = random.randint(20, 120)

#Fuel level
fuel_level = random.randint(26, 255)
print(f"Fuel level: {((100*fuel_level)/255):.1f}%")

#Motor temperature
motor_temp = 40+random.randint(50, 200)

#Transmission temperature
transmission_temp = 40+random.randint(50, 150)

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

        0x03: None,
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
        0x09: {
            0x02: list("STLDWHVP885VEY6FM".encode("ascii")),
            0x0A: list("Transm Ctrl Module".encode("ascii"))
        }
    }
}