# Pursotin

Pursottimesta näkee yhdellä silmäyksellä, mikä 3D-tulostin on vapaa, mikä tulostaa ja mistä voi hakea valmiin työn.

Tää on meidän miniprojekti Haaga-Helian Palvelinten hallinta -kurssille. Demossa simuloidaan neljää tulostinta. Jokaisella on oma tilavalo ja teksti: vapaa, tulostaa, valmis noudettavaksi tai häiriö.


# Tilataulun käyttö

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

## Miten demo toimii?

Parityössä toinen lähettää omalta virtuaaliselta Debianiltaan tulostimen tilapäivityksen. Esimerkiksi viesti `valmis` aiheeseen `tulostimet/02/tila` tarkoittaa, että kakkostulostimen työ on valmis noudettavaksi.

Mosquitto välittää viestin Python-sovellukselle, joka vastaanottaa sen Paholla. Flask tarjoaa tilatiedot selaimelle, ja JavaScript päivittää tulostimen kortin. Etädemossa Debian-koneet yhdistetään Tailscalella.

## Tekijät ja työnjako

- **Jere Pellinen ja Tommi Karell** Tommi teki python-koodit sekä 3d-tulostin simuloinnit sekä muokkasi javascriptiä tilataulusivulla. Jere teki ansiblen roolit sekä asetustedostot, ja loi alkuperäisen javascript ja hjtml sivun. Debuggaus Tailscalessa tehtiin yhdessä, ja debuggaus yleensäkin.

## Vaatimukset

- Debian 13, Git, Ansible ja käyttäjä, jolla on sudo-oikeudet.
- Selain tilataulun katseluun.
- Kahden koneen etädemoon lisäksi Tailscale molemmille koneille.

## Käyttöönotto

## Lähteet 
Tailscale.com
Mosquitto.com
Python ja javascript-koodin perusrakenteen luomisessa käytetty apuna CLoude -tekoälyä.
Html sivun ulkoasu ChatGPT -tekoälyllä

## Lisenssi

Pursotin on lisensoitu [GNU General Public License v3.0](https://www.gnu.org/licenses/gpl-3.0.html) -lisenssillä.
