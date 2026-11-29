# Pursotin

Pursottimesta näkee yhdellä silmäyksellä, mikä 3D-tulostin on vapaa, mikä tulostaa ja mistä voi hakea valmiin työn.

Tää on meidän miniprojekti Haaga-Helian Palvelinten hallinta -kurssille. Demossa simuloidaan neljää tulostinta. Jokaisella on oma tilavalo ja teksti: vapaa, tulostaa, valmis noudettavaksi tai häiriö.

## Projektin tilanne

Tilataulusta on HTML-prototyyppi, jossa voi kokeilla tilan vaihtumista napilla. Ensimmäinen tavoite on saada yksi MQTT-viesti vaihtamaan oikean tulostimen tila selaimessa.

## Miten demo toimii?

Parityössä toinen lähettää omalta virtuaaliselta Debianiltaan tulostimen tilapäivityksen. Esimerkiksi viesti `valmis` aiheeseen `tulostimet/02/tila` tarkoittaa, että kakkostulostimen työ on valmis noudettavaksi.

Mosquitto välittää viestin Python-sovellukselle, joka vastaanottaa sen Paholla. Flask tarjoaa tilatiedot selaimelle, ja JavaScript päivittää tulostimen kortin. Etädemossa Debian-koneet yhdistetään Tailscalella.

## Tekijät ja työnjako

- **Jere** tekee Ansible-playbookin, joka asentaa Mosquiton ja tilataulun Debianille, määrittää asetukset ja käynnistää palvelut, sekä luo html scriptin HTML sivuun joka kuiuntelee pythonin flaskia.
- **Tommi** tekee Python-sovelluksen ja yhdistää MQTT-viestit tilataulun selain­näkymään.

## Vaatimukset

- Debian 13, Git, Ansible ja käyttäjä, jolla on sudo-oikeudet.
- Selain tilataulun katseluun.
- Kahden koneen etädemoon lisäksi Tailscale molemmille koneille.

## Käyttöönotto


# Pursotin

## Käyttö

## Lisenssi

Pursotin on lisensoitu [GNU General Public License v3.0](https://www.gnu.org/licenses/gpl-3.0.html) -lisenssillä.
