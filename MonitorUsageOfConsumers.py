# NOTE: transfer this python script to the raspberry pi, in order for Rpi.GPIO module to be usable

# I used code from the following source to read the P1 port of the digital meter:
# http://gejanssen.com/howto/Slimme-meter-uitlezen/#mozTocId71758
# I gained insights into the output of the P1 port from following source:
# https://jensd.be/1205/linux/data-lezen-van-de-belgische-digitale-meter-met-de-p1-poort

# Take a look at these references:
#  OpbouwTelegramP1.png reference from 'Fluvius installateurs pdf', and GPIO_BOARDvsBCM.png

import sys
import serial  # todo: pip3 install pyserial on raspberry pi
import time
from datetime import datetime
from itertools import cycle
import RPi.GPIO as GPIO

GPIO.cleanup()
GPIO.setmode(GPIO.BOARD)

# todo: in the future bypassing of the relays is sometimes needed, mechanically
# todo: a GPIO.cleanup() is needed when this continuous script is halted.

# We will use BOARD notation for Raspberry Pi GPIO pins, 'BCM' notation uses another convention.

# Every consumer needs 1 relay
# Every relay module(4 relays together) needs a ground and a 5V pin.

# We define the output pins, to connect to the relays
UsableOutputPins = [11, 13, 15, 16, 18, 22, 29, 31, 32, 33, 35, 36, 37, 38]
# todo: maybe even more gpio pins can be used as regular output pins --> look up possibilities
#  we might run out of ground and 5V pins if too many relay modules are in use --> look up GPIO extension pin-boards


# Set COM port configurations
ser = serial.Serial()
ser.baudrate = 115200
ser.bytesize = serial.EIGHTBITS
ser.parity = serial.PARITY_NONE
ser.stopbits = serial.STOPBITS_ONE
ser.xonxoff = 0
ser.rtscts = 0
ser.timeout = 20
ser.port = "/dev/ttyUSB0"  # you can change ser.port to the specific port


##################################


class consumer:
    def __init__(self, name, power, MinimumOnTime, reset_time, period, stay_on=False, start_reset_time, time_switched_on=None, on_time_since_reset=0, time_since_reset=0, is_ON=False, Relay=None):
        self.name = name  # name of consumer
        self.power = power  # unit: Watts
        self.MinimumOnTime = MinimumOnTime  # unit: seconds
        self.reset_time = reset_time  # unit: seconds
        self.period = period  # unit: seconds
        self.stay_on = False
        self.start_reset_time = time.time()  # unit: seconds since 1 jan 1970
        self.time_switched_on = None
        self.on_time_since_reset = 0
        self.time_since_reset = 0
        self.isON = False
        self.Relay = UsableOutputPins.pop(0)  # pop() assigns first relay and removes it from 'usable' list.
        GPIO.setup(self.Relay, GPIO.OUT)  # set the GPIO pin to output

    def get_name(self):
        return self.name

    def get_power(self):
        return self.power

    def get_MinimumOnTime(self):
        return self.MinimumOnTime

    def get_reset_time(self):
        return self.reset_time

    def get_period(self):
        return self.period

    def get_stay_on(self):
        return self.stay_on

    def get_start_reset_time(self):
        return self.start_reset_time

    def get_time_switched_on(self):
        return self.time_switched_on

    def get_on_time_since_reset(self):
        return self.on_time_since_reset

    def get_time_since_reset(self):
        return self.time_since_reset

    def get_isON(self):
        return self.isON

    def get_Relay(self):
        return self.Relay

    def set_name(self, new_name):
        self.name = new_name

    def set_power(self, new_power):
        self.power = new_power

    def set_MinimumOnTime(self, new_MinimumOnTime):
        self.MinimumOnTime = new_MinimumOnTime

    def set_reset_time(self,new_reset_time):
        self.reset_time = new_reset_time

    def set_period(self, new_period):
        self.period = new_period

    def set_stay_on(self, boolean):
        self.stay_on = boolean

    def set_start_reset_time(self, new_start_reset_time):
        self.reset_time = new_start_reset_time

    def set_time_switched_on(self, new_time):
        self.time_switched_on = new_time

    def set_on_time_since_reset(self, new_on_time_since_reset):
        self.on_time_since_reset = new_on_time_since_reset

    def set_time_since_reset(self, new_time_since_reset):
        self.time_since_reset = new_time_since_reset

    def set_isON(self, boolean):
        self.isON = boolean


def read_p1():
    # Open COM port
    try:
        ser.open()
    except:
        sys.exit("Error in opening of %s." % ser.name)
    # if verbose > 0:
    #     ser.write(b"using this serial port")

    p1_teller = 0
    while p1_teller < 33:  # 32 lines of fluvius P1 output
        p1_line = ''
        # Read 1 line of the serial port
        try:
            p1_raw = ser.readline()
        except:
            sys.exit("Serial port %s couldn't be read." % ser.name)

        p1_str = str(p1_raw)
        p1_line = p1_str.strip()
        p1_line = p1_str.lstrip("b'")
        if verbose > 0:
            pass
            # uncomment these for more output
            print("Raw line:", p1_str)
            print("Stripped line:", p1_line)

        if "1.0.0" in p1_line:
            time_stamp = p1_line[10:22]  # YY/MM/DD/HH/MM/SS + W(winter) or S(summer)
        elif "1.8.1" in p1_line:
            used_day = p1_line[10:20]
        elif "1.8.2" in p1_line:
            used_night = p1_line[10:20]
        elif "2.8.1" in p1_line:
            injected_day = p1_line[10:20]
        elif "2.8.2" in p1_line:
            injected_night = p1_line[10:20]
        p1_teller = p1_teller + 1

    # Close port and show status
    try:
        ser.close()
    except:
        sys.exit("Oops %s. Program stopped. Couldn't close the serial port." % ser.name)

    unix_time_stamp = time.mktime(datetime.strptime(time_stamp, "%y%m%d%H%M%S").timetuple())
    used_total = (float(used_night) + float(used_day)) * 1000  # converting to Wh
    injected_total = (float(injected_night) + float(injected_day)) * 1000  # converting to Wh
    if verbose > 0:
        print("unix_time_stamp:", unix_time_stamp)
        print("used_day (kWh) :", float(used_day))
        print("used_night (kWh) :", float(used_night))
        print("injected_day", float(injected_day))
        print("injected_night", float(injected_night))
        # print("used_total (Wh) :", used_total)
        # print("injected_total (Wh) :", injected_total)
    return unix_time_stamp, used_total, injected_total


def next_consumer():
    # function returns next item in cycling list
    return next(ConsumerListCycle)


def monitoring_program(ConsumerList):
    if verbose > 0:
        print("Monitoring the following consumer(s):")
        for current_consumer in ConsumerList:
            print(current_consumer.get_name())

    previous_time_stamp, previous_used_total, previous_injected_total = read_p1()
    while True:
        current_consumer = next_consumer()
        if verbose > 0:
            print("current_consumer:", current_consumer.get_name())
        time.sleep(19)  # pause for 19 seconds
        next_time_stamp, next_used_total, next_injected_total = read_p1()

        time_difference = next_time_stamp - previous_time_stamp
        print("time_difference:", time_difference)

        used_difference = next_used_total - previous_used_total
        print("used_difference:", used_difference)
        injected_difference = next_injected_total - previous_injected_total
        print("injected_difference:", injected_difference)

        used_power = (used_difference * 3600) / time_difference  # unit: Watts
        injected_power = (injected_difference * 3600) / time_difference  # unit: Watts
        if verbose > 0:
            print("used_power (Watts):", used_power)
            print("injected_power (Watts):", injected_power)

        if injected_power >= current_consumer.get_power() and current_consumer.get_isON() == False:
            # if there is enough injection and current_consumer is off, turn on current_consumer
            print("Turning following consumer ON:", current_consumer.get_name(), "via this relay:", current_consumer.get_Relay())
            print()
            GPIO.output(current_consumer.get_Relay(), GPIO.LOW)  # switches relay ON (relays are in opposite setting)
            current_consumer.set_isON(True)
            current_consumer.set_time_switched_on(time.time())  # save the time current_consumer was switched on


        if used_power >= current_consumer.get_power() / 2 and current_consumer.get_isON() == True and current_consumer.get_stay_on() == False:
            running_time = time.time() - current_consumer.get_time_switched_on()
            if running_time > current_consumer.get_MinimumOnTime():
                print("Turning following consumer OFF:", current_consumer.get_name())
                GPIO.output(current_consumer.get_Relay(),
                            GPIO.HIGH)  # switches relay OFF (relays are in opposite setting)
                current_consumer.set_isON(False)
                current_consumer.set_on_time_since_reset(current_consumer.get_on_time_since_reset() + running_time)


        if current_consumer.get_reset_time() is not None:  # logic only for consumers with periods and resets
            current_consumer.set_time_since_reset(time.time() - current_consumer.get_start_reset_time())
            if current_consumer.get_reset_time() <= current_consumer.get_time_since_reset() and current_consumer.get_on_time_since_reset() < current_consumer.get_period():
                if current_consumer.get_isON() == False:
                    print("Turning following consumer ON:", current_consumer.get_name(), "via this relay:",
                          current_consumer.get_Relay())
                    print()
                    GPIO.output(current_consumer.get_Relay(),
                                GPIO.LOW)  # switches relay ON (relays are in opposite setting)
                    current_consumer.set_isON(True)
                    current_consumer.set_time_since_reset(0)
                    current_consumer.set_on_time_since_reset(0)
                    current_consumer.set_start_reset_time(time.time())
                current_consumer.set_stay_on(True)

                current_consumer.set_time_since_reset(0)
                current_consumer.set_on_time_since_reset(0)
                current_consumer.set_start_reset_time(time.time())

        if time.time() - current_consumer.get_start_reset_time() >= current_consumer.get_period():
            current_consumer.set_stay_on(False)

        previous_time_stamp = next_time_stamp
        previous_used_total = next_used_total
        previous_injected_total = next_injected_total


# ####################### RUN #######################
verbose = 1  # Set to 1 to see more output, 0 for less output
if verbose > 0:
    print("reading DSMR P1 V5.0.2 ")

# Define electric consumers, with their needed power and minimum running time in seconds. The program automatically
# changes the gpio pin for every consumer to be in output mode.
# consumer( name, power, MinimumOnTime, reset_time, period, start_reset_time, time_switched_on=None,
# on_time_since_reset=0, time_since_reset=0, is_ON=False, Relay=None)
BoilerOldHouse = consumer("BoilerOldHouse", 3000, 30, 3*24*60*60, 5*60*60)
# BoilerNewHouse = consumer("BoilerNewHouse", 3000, 30, 3*24*60*60)
# CarCharger = consumer('CarCharger', 3500, 60, 12*60*60)
HeatPump = consumer("HeatPump Pool", 4000, 300, None, None)

# Add the defined consumers to a list (by order of importance...)
MyConsumerList = [BoilerOldHouse, HeatPump]
ConsumerListCycle = cycle(MyConsumerList)
monitoring_program(MyConsumerList)

#  e.g.  ConsumerList = [BoilerConsumer, CarCharger, HeatPump, Fridge, WashingMachine, DryingMachine, Dishwasher]
#  for every consumer keep track of time_usage it was on,
#  in the last three days(for boiler) other interval for
#  other consumers(car= last 24hours), heatpump(no importance)
