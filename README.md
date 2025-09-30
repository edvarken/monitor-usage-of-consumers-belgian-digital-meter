# monitor-usage-of-consumers-belgian-digital-meter
- Reading out the Belgian digital energy meter of type: Sagecom T211-D (3-phase connection) via the P1 port each second.
- Basic monitoring of a few >1kW appliances based on injection/consumption of energy (injection occurs when solar panels produce more energy than what is consumed).
This is done using a python script running on a Raspberry Pi 4 to read the P1 port of the digital energy meter, which then decides based on injection/consumption what appliances to turn on/off with GPIO pins that control a few relays.
# acknowledgements
- I used code from following source to read the P1 port of the digital meter:
http://gejanssen.com/howto/Slimme-meter-uitlezen/#mozTocId71758
- I gained insights into the output of the P1 port from following source:
https://jensd.be/1205/linux/data-lezen-van-de-belgische-digitale-meter-met-de-p1-poort
