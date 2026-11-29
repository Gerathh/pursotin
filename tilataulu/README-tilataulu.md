
# Tilataulu

Pieni status board 3D-tulostimille. Tilat: vapaa, tulostaa, hairio, valmis.

Mosquitto (MQTT) välittää viestit, Python (paho + flask) kuuntelee ja jakaa tilan
selaimelle, JavaScript päivittää sivun sekunnin välein.

## Tarvittavat paketit
    sudo apt install python3-flask python3-paho-mqtt mosquitto-clients

## Käynnistys
    MQTT_HOST=localhost python3 tilataulu.py
Taulu: http://localhost:5000

## Tilan vaihto ja simulointi
    MQTT_HOST=100.x.y.z ./tila.sh 2 hairio
    MQTT_HOST=100.x.y.z ./simuloi.sh 1 20 Anturikotelo.stl
