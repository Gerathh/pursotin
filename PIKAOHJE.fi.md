# Pursotin – pikaohje suomeksi

Pursotin näyttää 3D-tulostimien tilanteen selaimessa. Debianin graafisella simulaattorilla voit käynnistää tulostustyön, seurata sen etenemistä ja kuitata valmiin työn noudetuksi. Kokeiluun ei tarvita fyysistä tulostinta.

**Haluatko vain katsoa, miltä taulu näyttää?** [Avaa valmis esimerkkilaboratorio selaimessa](https://gerathh.github.io/pursotin/tilataulu/?preview). Omia simulaatioita varten asenna Pursotin alla olevan ohjeen mukaan.

## Ennen asennusta (prerequisites)

| Tarvitset | Mitä teet itse |
|---|---|
| Debian 13 (Trixie), APT ja systemd | Asenna Debian tavalliselle tietokoneelle tai virtuaalikoneeseen ja käynnistä se. Playbook on testattu Debian 13:ssa. Pelkkä `apt` muussa Linux-jakelussa ei takaa yhteensopivuutta. |
| Verkkoyhteys ja toimiva Debian-pakettipeili | Valitse Debianin asennuksessa verkkopakettipeili. Asennus hakee paketit APT:llä ja lähdekoodin GitHubista. |
| Tavallinen käyttäjä ja sudo-oikeus | Luo asennuksessa oma käyttäjätunnus. Kun jätät root-salasanan tyhjäksi, Debianin asennus antaa ensimmäiselle käyttäjälle sudo-oikeuden. Alla on ohje myös koneelle, jossa root-salasana on jo asetettu. |
| Graafinen työpöytä ja selain simulaattorin käyttöön | Helpoin tapa uudella koneella on valita Debianin ohjelmistovalinnassa **Debian desktop environment** ja **Xfce**. Myös jo asennettu työpöytä käy. Pelkkä palvelin voi toimia tekstikonsolissa, jos ajat GUI:ta toisella koneella. |

[Debian 13:n asennusopas](https://www.debian.org/releases/trixie/installmanual)

### Jos Debian on jo asennettu minimiasennuksena

1. Kirjaudu tavallisella käyttäjätunnuksellasi. Tarkista tunnuksesi komennolla `whoami`. Kokeile sitten `sudo -v`. Jos se hyväksyy oman salasanasi, siirry kohtaan 3.
2. Jos `sudo` puuttuu tai käyttäjältä puuttuu oikeus, aja `su -` ja anna **root-salasana**. Aja seuraavat komennot rootina. Korvaa `OMA_TUNNUS` edellisen kohdan käyttäjänimellä.

   ```bash
   apt update && apt install -y sudo
   adduser OMA_TUNNUS sudo
   exit
   ```

   Kirjaudu kokonaan ulos ja takaisin omalla tunnuksellasi, jotta ryhmäjäsenyys tulee voimaan. Kokeile uudelleen `sudo -v`. Jos sinulla ei ole root-salasanaa eikä sudo-oikeutta, pyydä koneen ylläpitäjää tekemään tämä vaihe.
3. Jos kone käynnistyy tekstikonsoliin ja haluat käyttää simulaattoria **tällä koneella**, asenna työpöytä ja selain omalla käyttäjätunnuksellasi:

   ```bash
   sudo apt update && sudo apt install -y task-xfce-desktop firefox-esr
   sudo systemctl set-default graphical.target
   sudo systemctl start lightdm
   ```

   Kirjaudu graafiseen työpöytään. Jos työpöytä ja selain ovat jo käytössä, voit jatkaa suoraan vaiheeseen 1.

## 1. Asenna Git ja Ansible

Avaa terminaali Debian 13:n työpöydällä omalla käyttäjätunnuksellasi. Tarvitset sudo-oikeudet. Jos Git, Ansible ja CA-varmenteet ovat jo asennettuina, siirry suoraan vaiheeseen 2.

```bash
sudo apt update && sudo apt install -y ca-certificates git ansible
```

## 2. Hae Pursotin

**Ensimmäisellä kerralla** aja:

```bash
git clone https://github.com/Gerathh/pursotin.git ~/pursotin
cd ~/pursotin
```

**Jos sinulla on jo Pursotin kansiossa `~/pursotin`**, päivitä nykyinen kopio:

```bash
cd ~/pursotin && git pull --ff-only
```

## 3. Asenna ja käynnistä demo

Aja projektin kansiossa:

```bash
ansible-playbook site.yml -K -e pursotin_local_demo=true
```

Kun näet kysymyksen `BECOME password:`, anna oman Debian-tunnuksesi sudo-salasana. Ansible asentaa palvelut ja simulaattorin, luo tunnukset ja SQLite-tietokannan sekä käynnistää tilataulun. Demoasetus sallii noutokuittauksen paikallisessa live-taulussa ilman erillistä kirjautumista.

Kun lopun `PLAY RECAP` näyttää `failed=0` ja `unreachable=0`, asennus on valmis. Tilataulu käynnistyy jatkossa Debianin mukana. Tarkista vielä komennolla `systemctl is-active pursotin mosquitto`, että saat kaksi `active`-riviä.

## 4. Tee ensimmäinen tulostus

1. Avaa Debianin sovellusvalikosta **Pursotin-simulaattori**. Käytä samaa käyttäjätunnusta, jolla ajoit asennuksen.
2. Jätä **Etäyhteys Tailscalella** pois päältä. Valitse tulostimeksi **Havu**, nimeksi `Anturikotelo.stl` ja kestoksi **30 sekuntia**.
3. Paina **Avaa live-taulu**. Palaa simulaattorin ikkunaan ja paina **Käynnistä tulostus**. Havun kortissa näkyvät työn nimi, edistyminen ja jäljellä oleva aika.
4. Jos haluat tulostaa samaan aikaan toisella tulostimella, valitse samassa ikkunassa esimerkiksi **Säde**, anna työn tiedot ja käynnistä se. Havun työ jatkuu taustalla. **Simuloi häiriö** keskeyttää vain valitun tulostimen työn.
5. Valmis työ varaa tulostimen noutoon asti. Kun kortissa lukee **Noudettavissa**, paina selaimessa **Merkitse noudetuksi**. Kortti vaihtuu vihreäksi ja näyttää **Valmis tulostamaan**.

![Pursotin-simulaattori Debianissa. Havulle on valittu 30 sekunnin työ ja PLA-filamentti.](images/GUIsimu.png)

Jos selainikkuna jäi avaamatta, [avaa oman Debian-koneen live-taulu](http://localhost:5000/?simulator). Sovellusvalikon käynnistimen vaihtoehtona voit avata simulaattorin työpöydän terminaalista komennolla `python3 /opt/pursotin/tilataulu/simulaattori.py`.

### Ohjaus toiselta Debian-koneelta

**Lisäedellytykset vain etäkäyttöön:** molemmilla koneilla pitää olla Tailscale, oikeus samaan Tailscale-verkkoon sekä sallittu SSH-yhteys ohjainkoneelta palvelimelle. Paikallinen demo toimii ilman näitä vaiheita.

- **Molemmilla koneilla:** asenna Tailscale [Debian Trixien virallisen pakettiohjeen](https://pkgs.tailscale.com/stable/#debian-trixie) mukaan. Aja `sudo tailscale up` ja suorita selaimen kirjautuminen. Tarkista komennolla `tailscale status`, että palvelin näkyy ohjainkoneella.
- **Palvelimella:** aja Pursotin-kansiossa `ansible-playbook site.yml -K -e pursotin_local_demo=true -e pursotin_install_ssh_server=true`. Voit käyttää tätä komentoa jo vaiheessa 3. Se asentaa myös OpenSSH-palvelimen, käynnistää sen ja asettaa sen käynnistymään Debianin mukana. Tarkista tila komennolla `systemctl is-active ssh`. Valinnan pois jättäminen myöhemmällä ajolla jättää olemassa olevan SSH-palvelun ennalleen. Katso palvelimen Tailscale-osoite komennolla `tailscale ip -4`. Katso SSH-palvelimen avaimen sormenjälki komennolla `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`.
- **Ohjainkoneella:** asenna `sudo apt install -y openssh-client`. Jos sinulla ei vielä ole SSH-avainta, luo se komennolla `ssh-keygen -t ed25519`. Kopioi julkinen avain komennolla `ssh-copy-id KÄYTTÄJÄ@OSOITE`. Käytä palvelimen asennuksen tehnyttä käyttäjää ja palvelimen Tailscale-osoitetta. Vertaa ensimmäisen yhteyden sormenjälkeä palvelimella näkyneeseen ennen hyväksymistä. Jos avain on suojattu salalauseella, lataa se työpöytäistunnon SSH-agenttiin komennolla `ssh-add ~/.ssh/id_ed25519`.
- **Testaa ohjainkoneella:** `ssh -o BatchMode=yes KÄYTTÄJÄ@OSOITE whoami`. Kun saat palvelimen käyttäjänimen ilman salasanakyselyä, etäohjain voi käyttää samaa yhteyttä.

1. Tee ohjainkoneella vaiheet 1 ja 2.
2. Asenna pelkkä etäohjain komennolla `ansible-playbook simulator-client.yml -K`.
3. Avaa **Pursotin-simulaattori (etä)** ja anna palvelimen SSH-osoite, esimerkiksi `jere@lab-debian`. Korvaa esimerkki oman palvelimesi tunnuksella ja Tailscale-nimellä.
4. Paina **Avaa live-taulu** ja käynnistä työ kuten vaiheessa 4. Pidä simulaattorin ikkuna auki SSH-tunnelin käytön ajan.

[SSH-yhteyden testaus ja tarkemmat asennusohjeet englanniksi](README.md#run-the-controls-from-another-debian-computer-over-tailscale)
