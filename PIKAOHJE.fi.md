# Pursotin – pikaohje suomeksi

Pursotin näyttää 3D-tulostimien tilanteen selaimessa. Debianin graafisella simulaattorilla voit käynnistää tulostustyön, seurata sen etenemistä ja kuitata valmiin työn noudetuksi. Kokeiluun ei tarvita fyysistä tulostinta.

**Haluatko vain katsoa, miltä taulu näyttää?** [Avaa valmis esimerkkilaboratorio selaimessa](https://gerathh.github.io/pursotin/tilataulu/?preview). Omia simulaatioita varten asenna Pursotin alla olevan ohjeen mukaan.

## 1. Asenna Git ja Ansible

Avaa terminaali Debian 13:n työpöydällä omalla käyttäjätunnuksellasi. Tarvitset sudo-oikeudet. Jos Git ja Ansible ovat jo asennettuina, siirry suoraan vaiheeseen 2.

```bash
sudo apt update && sudo apt install -y git ansible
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

Kun lopun `PLAY RECAP` näyttää `failed=0` ja `unreachable=0`, asennus on valmis. Tilataulu käynnistyy jatkossa Debianin mukana.

## 4. Tee ensimmäinen tulostus

1. Avaa Debianin sovellusvalikosta **Pursotin-simulaattori**. Käytä samaa käyttäjätunnusta, jolla ajoit asennuksen.
2. Jätä **Etäyhteys Tailscalella** pois päältä. Valitse tulostimeksi **Havu**, nimeksi `Anturikotelo.stl` ja kestoksi **30 sekuntia**.
3. Paina **Avaa live-taulu**. Palaa simulaattorin ikkunaan ja paina **Käynnistä tulostus**. Havun kortissa näkyvät työn nimi, edistyminen ja jäljellä oleva aika.
4. Kun kortissa lukee **Noudettavissa**, paina selaimessa **Merkitse noudetuksi**. Kortti vaihtuu vihreäksi ja näyttää **Valmis tulostamaan**.

![Pursotin-simulaattori Debianissa. Havulle on valittu 30 sekunnin työ ja PLA-filamentti.](images/GUIsimu.png)

Jos selainikkuna jäi avaamatta, [avaa oman Debian-koneen live-taulu](http://localhost:5000/?simulator). Sovellusvalikon käynnistimen vaihtoehtona voit avata simulaattorin työpöydän terminaalista komennolla `python3 /opt/pursotin/tilataulu/simulaattori.py`.

### Ohjaus toiselta Debian-koneelta

Pidä varsinainen Pursotin-palvelin käynnissä. Toisella Debian-työpöydällä tarvitset Tailscale-yhteyden palvelimeen ja toimivan SSH-kirjautumisen palvelimen simulaattoria käyttävälle tunnukselle.

1. Tee ohjainkoneella vaiheet 1 ja 2.
2. Asenna pelkkä etäohjain komennolla `ansible-playbook simulator-client.yml -K`.
3. Avaa **Pursotin-simulaattori (etä)** ja anna palvelimen SSH-osoite, esimerkiksi `jere@lab-debian`. Korvaa esimerkki oman palvelimesi tunnuksella ja Tailscale-nimellä.
4. Paina **Avaa live-taulu** ja käynnistä työ kuten vaiheessa 4. Pidä simulaattorin ikkuna auki SSH-tunnelin käytön ajan.

[SSH-yhteyden testaus ja tarkemmat asennusohjeet englanniksi](README.md#run-the-controls-from-another-debian-computer-over-tailscale)
