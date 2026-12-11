import serial

ser = serial.Serial("COM1", baudrate=9600, timeout=1)  # Change the Comm Port #
ser.write(
    __import__("os").environ["LAB_SERIAL_USERNAME"].encode("utf-8") + b"\n"
)  # If there is a console username and pass, enter here
ser.write(__import__("os").environ["LAB_SERIAL_PASSWORD"].encode("utf-8") + b"\n")

response = ser.read(1024)
print(response.decode("utf-8"))

ser.close()
