import os
import sqlite3
import random
import re
import string
import json
from flask import Flask, request, jsonify, render_template_string, session

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "netmaster_studio_secret_2026")

DB_PATH = os.environ.get("DB_PATH", "netmaster_studio.db")
QUESTIONS_FILE = os.environ.get("QUESTIONS_FILE", "savollar.txt")

TOPICS = [
    "1. Tarmoq Asoslari: PAN, LAN, MAN, WAN",
    "2. Tarmoq Topologiyalari va Kabellar (UTP, Optik)",
    "3. Tarmoq Qurilmalari: Hub, Switch, Router, Firewall",
    "4. OSI Modeli (1-4 Qatlamlar va PDU)",
    "5. OSI Modeli (5-7 Qatlamlar) va TCP/IP",
    "6. Transport Protokollari: TCP vs UDP va Portlar",
    "7. MAC-manzil, Ethernet va ARP Protokoli",
    "8. IPv4 Manzillash: Sinflar, Private/Public IP",
    "9. Subnetting, CIDR va VLSM Hisoblash",
    "10. IPv6 Manzillash Asoslari",
    "11. Marshrutlash (Routing): Static, RIP, OSPF, BGP",
    "12. Ilova Protokollari, VLAN, NAT va Xavfsizlik"
]

GAME_MODES = [
    {
        "id": "classic_test",
        "icon": "📝",
        "title": "Klassik Tarmoq Testi (4 Variantli)",
        "desc": "Savolga mos to'g'ri tarmoq atamasi, port yoki protokolni 4 ta variantdan tanlang."
    },
    {
        "id": "fill_typing",
        "icon": "⌨️",
        "title": "Bo'sh Joyni To'ldirish (Klaviaturadan Yozish)",
        "desc": "Tarmoq qoidasi yoki buyruqdagi tushirib qoldirilgan kalit so'zni klaviaturadan yozing."
    },
    {
        "id": "fill_blocks",
        "icon": "🧩",
        "title": "Bo'sh Joyni To'ldirish (Blokli)",
        "desc": "Bo'sh o'rinlarga pastdagi mos protokol, port yoki qatlam blokini tanlab joylashtiring."
    },
    {
        "id": "net_match",
        "icon": "🔗",
        "title": "Protokol va Portlarni Moslashtirish",
        "desc": "Tarmoq protokollari va qurilmalarini ularning porti yoki aniq vazifasiga ulang."
    },
    {
        "id": "troubleshooter",
        "icon": "🛠️",
        "title": "Tarmoq Detektivi (Xatoni Tuzatish)",
        "desc": "Noto'g'ri konfiguratsiya yoki tarmoq xatosini aniqlab, to'g'rilab yozing."
    },
    {
        "id": "packet_sim",
        "icon": "📡",
        "title": "Subnet & Paket Simulyatori",
        "desc": "Berilgan IP/CIDR va tarmoq topologiyasi jadvali asosida aniq natijani hisoblang."
    },
    {
        "id": "blitz_tf",
        "icon": "⚡",
        "title": "Tezkor Tarmoq Dueti (Blitz)",
        "desc": "Berilgan tarmoq ta'rifi va javob mos kelishini tezkor To'g'ri yoki Noto'g'ri deb baholang."
    }
]

LESSONS_DATA = {
    "1. Tarmoq Asoslari: PAN, LAN, MAN, WAN": {
        "title": "1-Mavzu: Kompyuter Tarmoqlari Asoslari va Qamrov Turlari",
        "why": "Kompyuterlar, serverlar va smartfonlar o'rtasida fayllar, internet va resurslarni tezkor almashish uchun tarmoq arxitekturasini bilish shart.",
        "desc": "Kompyuter tarmog'i — aloqa kanallari (kabel yoki simsiz) orqali o'zaro bog'langan qurilmalar majmuasi. Geografik qamroviga ko'ra ular 4 asosiy turga bo'linadi.",
        "steps": [
            "1-qadam: PAN (Personal Area Network) — 10 metrgacha bo'lgan shaxsiy tarmoq (Bluetooth, USB, smartwatch).",
            "2-qadam: LAN (Local Area Network) — bitta xona, uy, maktab yoki ofis ichidagi yuqori tezlikdagi lokal tarmoq (Ethernet, Wi-Fi).",
            "3-qadam: MAN (Metropolitan Area Network) — bitta shahar miqyosidagi tarmoq; WAN (Wide Area Network) — davlatlar va qit'alarni bog'lovchi global tarmoq (masalan, Internet)."
        ],
        "syntax": "PAN  -> 1-10 metr (Bluetooth, NFC)\nLAN  -> 10m - 1km (Ofis, Universitet, Ethernet 1-10 Gbps)\nMAN  -> 5km - 50km (Shahar magistral optik halqasi)\nWAN  -> 100km+ (Global Internet, MPLS, Sun'iy yo'ldosh)",
        "mistakes": [
            "Wi-Fi ni har doim Internet bilan adashtirish (Wi-Fi — bu faqat simsiz LAN texnologiyasi, internet bo'lmasa ham WLAN ishlaydi).",
            "LAN va WAN farqini faqat kabel bor-yo'qligida deb o'ylash (asosiy farq — geografik masofa va boshqaruv hududi)."
        ],
        "example": "ping 8.8.8.8 -t  # WAN (Global Internet) ulanishini tekshirish"
    },
    "2. Tarmoq Topologiyalari va Kabellar (UTP, Optik)": {
        "title": "2-Mavzu: Fizik Topologiyalar va Aloqa Kabellari",
        "why": "Tarmoq uzilib qolmasligi, signal so'nmasligi va kerakli tezlikni olish uchun to'g'ri topologiya va kabel standartini tanlash zarur.",
        "desc": "Topologiya — qurilmalarning fizik yoki mantiqiy joylashuv sxemasi. Ma'lumot uzatish muhiti esa mis kabellar (Twisted Pair), optik tola va radio to'lqinlardan iborat.",
        "steps": [
            "1-qadam: Yulduz (Star) topologiyasida barcha kompyuterlar markaziy Switch ga ulanadi — bitta kabel uzilsa, qolganlar ishlayveradi.",
            "2-qadam: UTP (Unshielded Twisted Pair) Cat5e (1 Gbps) va Cat6 (10 Gbps, 55m gacha) kabellari RJ-45 konnektori bilan siqiladi.",
            "3-qadam: Uzoq masofalar (100 metrdan ortiq) va elektromagnit shovqin bor joylarda Optik tola (Single-mode / Multi-mode) ishlatiladi."
        ],
        "syntax": "T568B (Eng ko'p ishlatiladigan RJ-45 tartibi):\n1. Oq-Zarg'aldoq | 2. Zarg'aldoq | 3. Oq-Yashil | 4. Ko'k\n5. Oq-Ko'k       | 6. Yashil    | 7. Oq-Jigarrang | 8. Jigarrang\n\nStraight-Through: Kompyuter <-> Switch (ikkala uchi T568B)\nCrossover: Switch <-> Switch (eski qurilmalarda T568A <-> T568B)",
        "mistakes": [
            "UTP mis kabelini 100 metrdan uzun tortish (100m dan keyin signal so'nadi — Attenuation).",
            "Kuchli elektr kabellari yonidan ekranlanmagan UTP kabel o'tkazish (elektromagnit xalaqit — EMI keltirib chiqaradi)."
        ],
        "example": "UTP Cat6 maksimal uzunligi = 100 metr | Optik tola = 40+ km"
    },
    "3. Tarmoq Qurilmalari: Hub, Switch, Router, Firewall": {
        "title": "3-Mavzu: Tarmoq Qurilmalari va Ularning Ishlash Prinsipi",
        "why": "Kichik ofis yoki yirik korxona tarmog'ini loyihalashda qaysi qurilma trafikka qanday ishlov berishini aniq bilish kerak.",
        "desc": "Har bir tarmoq qurilmasi ma'lum bir manzil turi (MAC yoki IP) va OSI qatlami asosida qaror qabul qiladi.",
        "steps": [
            "1-qadam: Hub (1-qatlam) — kelgan signalni barcha portlarga ko'r-ko'rona tarqatadi (kolliziya yaratadi, eskirgan).",
            "2-qadam: Switch (2-qatlam) — MAC-manzillar jadvali (CAM Table) asosida kadrni faqat kerakli portga yo'naltiradi.",
            "3-qadam: Router (3-qatlam) — turli tarmoqlarni (masalan, LAN va Internetni) IP-manzil va Routing Table orqali bog'laydi. Firewall esa xavfsizlik qoidalari asosida trafikni filtrlaydi."
        ],
        "syntax": "Repeater / Hub -> OSI 1-qatlam (Bitlar, bitta Collision Domain)\nSwitch (L2)     -> OSI 2-qatlam (MAC-manzil jadvali, har port alohida Collision Domain)\nRouter         -> OSI 3-qatlam (IP-manzil, Broadcast Domain ni ajratadi)\nFirewall       -> L3-L7 (Port, IP va paket tarkibini filtrlaydi)",
        "mistakes": [
            "Switch ni Router o'rnida ishlatib, ikki xil tarmoqni (masalan, 192.168.1.0 va 10.0.0.0) ulashga urinish.",
            "Switch broadcast trafigni to'xtatadi deb o'ylash (Broadcast faqat Router orqali to'xtatiladi)."
        ],
        "example": "Switch -> MAC jadval (CAM) | Router -> IP Routing jadval"
    },
    "4. OSI Modeli (1-4 Qatlamlar va PDU)": {
        "title": "4-Mavzu: OSI Modelining Quyi Qatlamlari (1–4 Qatlamlar)",
        "why": "Tarmoqdagi nosozliklarni bosqichma-bosqich (kabeldan boshlab dasturgacha) topish va turli ishlab chiqaruvchilar qurilmalarini moslashtirish uchun OSI modeli standart hisoblanadi.",
        "desc": "OSI (Open Systems Interconnection) 7 qatlamdan iborat. 1-4 qatlamlar ma'lumotni fizik va mantiqiy tashish (Media/Transport) vazifasini bajaradi.",
        "steps": [
            "1-qatlam (Physical): Bitlarni (0 va 1) elektr impulsi, yorug'lik yoki radio to'lqinga aylantiradi. PDU: Bit.",
            "2-qatlam (Data Link): MAC-manzillar bilan ishlaydi, xatolarni (FCS/CRC) tekshiradi. PDU: Frame (Kadr).",
            "3-qatlam (Network): IP-manzillash va eng qisqa marshrutni tanlash. PDU: Packet (Paket).",
            "4-qatlam (Transport): Port raqamlari, segmentatsiya va ishonchli yetkazish (TCP/UDP). PDU: Segment / Datagram."
        ],
        "syntax": "4. Transport  -> PDU: Segment (TCP) / Datagram (UDP) | Portlar\n3. Network    -> PDU: Packet  | IP-manzil, Router, ICMP\n2. Data Link  -> PDU: Frame   | MAC-manzil, Switch, Ethernet, ARP\n1. Physical   -> PDU: Bit     | Kabel, Wi-Fi, Hub, Repeater",
        "mistakes": [
            "2-qatlam (Frame) va 3-qatlam (Packet) birliklarini adashtirish.",
            "IP-manzilni Data Link (2-qatlam) ga tegishli deb hisoblash."
        ],
        "example": "Data -> Segment (L4) -> Packet (L3) -> Frame (L2) -> Bits (L1)"
    },
    "5. OSI Modeli (5-7 Qatlamlar) va TCP/IP": {
        "title": "5-Mavzu: OSI Yuqori Qatlamlari (5–7) va TCP/IP Modeli",
        "why": "Foydalanuvchi ishlatadigan brauzer, pochta va messenjerlar tarmoq bilan qanday muloqot qilishini va real internetda ishlaydigan TCP/IP stekini tushunish uchun zarur.",
        "desc": "OSI ning 5–7 qatlamlari dasturlar bilan ishlaydi. Amaliyotda esa 4 qatlamli TCP/IP (DoD) modeli qo'llaniladi.",
        "steps": [
            "5-qatlam (Session): Ikki qurilma o'rtasida aloqa seansini ochish, boshqarish va yopish.",
            "6-qatlam (Presentation): Ma'lumotni shifrlash (SSL/TLS), siqish (ZIP/JPEG) va kodlash (UTF-8, ASCII).",
            "7-qatlam (Application): Foydalanuvchi dasturlari uchun tarmoq xizmatlari (HTTP, DNS, SMTP, FTP)."
        ],
        "syntax": "OSI (7 qatlam)              TCP/IP (4 qatlam)\n7. Application  \\\n6. Presentation  }  --->   4. Application (HTTP, DNS, SSH)\n5. Session      /\n4. Transport        --->   3. Transport (TCP, UDP)\n3. Network          --->   2. Internet (IP, ICMP, ARP)\n2. Data Link    \\\n1. Physical      }  --->   1. Network Access (Ethernet, Wi-Fi)",
        "mistakes": [
            "Chrome yoki Telegram dasturining o'zini 7-qatlam deb o'ylash (7-qatlam — bu dastur ishlatadigan HTTP/HTTPS protokoli).",
            "Shifrlash (TLS/SSL) ni Transport qatlamida deb hisoblash (u 6-Presentation qatlamiga kiradi)."
        ],
        "example": "Inkapsulyatsiya: L7 -> L6 -> L5 -> L4 -> L3 -> L2 -> L1"
    },
    "6. Transport Protokollari: TCP vs UDP va Portlar": {
        "title": "6-Mavzu: TCP va UDP Protokollari hamda Muhim Portlar",
        "why": "Nima uchun fayl yuklaganda bitta ham bayt yo'qolmasligi, jonli video qo'ng'iroqda esa tezlik birinchi o'rinda turishini tushunish uchun kerak.",
        "desc": "Transport qatlamida ikkita asosiy protokol ishlaydi: ishonchli TCP va tezkor UDP. Ilovalarni ajratish uchun 0 dan 65535 gacha bo'lgan Port raqamlari ishlatiladi.",
        "steps": [
            "1-qadam: TCP ulanish o'rnatish uchun 3-Way Handshake (SYN -> SYN-ACK -> ACK) bajaradi, yo'qolgan paketlarni qayta yuboradi.",
            "2-qadam: UDP ulanish o'rnatmaydi (Connectionless), sarlavhasi kichik (8 bayt) va juda tez ishlaydi (DNS, VoIP, Online o'yinlar).",
            "3-qadam: Well-Known portlar (0–1023) tizim xizmatlariga biriktirilgan."
        ],
        "syntax": "FTP: 20, 21 (TCP) | SSH: 22 (TCP)   | Telnet: 23 (TCP)\nSMTP: 25 (TCP)    | DNS: 53 (UDP/TCP)| DHCP: 67, 68 (UDP)\nHTTP: 80 (TCP)    | POP3: 110 (TCP) | IMAP: 143 (TCP)\nHTTPS: 443 (TCP)  | RDP: 3389 (TCP/UDP)",
        "mistakes": [
            "DNS ni faqat TCP da ishlaydi deb o'ylash (oddiy DNS so'rovlar UDP 53 da, katta zona uzatish TCP 53 da ishlaydi).",
            "Telnet (23) va SSH (22) ni bir xil xavfsizlikda deb bilish (Telnet shifrlanmagan, SSH shifrlangan)."
        ],
        "example": "TCP 3-Way Handshake: Client --[SYN]--> Server --[SYN+ACK]--> Client --[ACK]--> Server"
    },
    "7. MAC-manzil, Ethernet va ARP Protokoli": {
        "title": "7-Mavzu: MAC-manzil va ARP (Address Resolution Protocol)",
        "why": "Bitta lokal tarmoq ichida kompyuterlar IP-manzilni bilgan holda bir-birining fizik (MAC) manzilini qanday topishini tushunish uchun zarur.",
        "desc": "MAC-manzil — tarmoq kartasiga (NIC) zavodda yozilgan 48-bitli (6 bayt) o'n oltilik fizik manzil. ARP esa IP-manzil orqali MAC-manzilni aniqlaydi.",
        "steps": [
            "1-qadam: MAC-manzil 12 ta o'n oltilik belgidan iborat (masalan: 00:1A:2B:3C:4D:5E). Birinchi 24 bit — ishlab chiqaruvchi kodi (OUI).",
            "2-qadam: Agar kompyuterda manzilning MAC-adresi bo'lmasa, tarmoqqa Broadcast ARP Request (FF:FF:FF:FF:FF:FF) yuboradi.",
            "3-qadam: Tegishli IP egasi o'z MAC-manzilini Unicast ARP Reply orqali qaytaradi va u ARP keshga yoziladi."
        ],
        "syntax": "MAC-manzil: 48 bit (6 bayt) -> AA:BB:CC:11:22:33\nBroadcast MAC: FF:FF:FF:FF:FF:FF\nBuyruqlar: arp -a (ARP jadvalini ko'rish) | ipconfig /all",
        "mistakes": [
            "ARP so'rovini Router orqali boshqa shahardagi tarmoqqa o'tadi deb o'ylash (ARP faqat bitta Broadcast Domain / LAN ichida ishlaydi).",
            "MAC-manzilni 32-bitli deb adashtirish (32-bit bu IPv4, MAC esa 48-bit)."
        ],
        "example": "arp -a   # Kompyuterdagi IP <-> MAC moslik jadvalini ko'rish"
    },
    "8. IPv4 Manzillash: Sinflar, Private/Public IP": {
        "title": "8-Mavzu: IPv4 Manzillash Tizimi, Sinflar va Maxsus Manzillar",
        "why": "Har bir qurilmaga tarmoqda noyob mantiqiy manzil berish va internetga chiqadigan hamda ichki IP manzillarni ajratish uchun fundamental bilim.",
        "desc": "IPv4 — 32-bitli (4 oktetli, nuqta bilan ajratilgan o'nlik sonlar) mantiqiy manzil. Masalan: 192.168.1.10.",
        "steps": [
            "1-qadam: A sinf (1–126), B sinf (128–191), C sinf (192–223), D sinf (224–239 Multicast), E sinf (240–255 Eksperimental).",
            "2-qadam: 127.0.0.0/8 — Loopback (o'zini-o'zi tekshirish, 127.0.0.1). 169.254.0.0/16 — APIPA (DHCP server topilmaganda avtomatik olinadigan IP).",
            "3-qadam: Private (ichki) IP lar internetda marshrutlanmaydi, ular uchun NAT kerak."
        ],
        "syntax": "Private IP diapazonlari (RFC 1918):\nA sinf: 10.0.0.0    - 10.255.255.255  (/8)\nB sinf: 172.16.0.0  - 172.31.255.255  (/12)\nC sinf: 192.168.0.0 - 192.168.255.255 (/16)",
        "mistakes": [
            "172.32.0.1 ni Private IP deb o'ylash (Private B sinf faqat 172.16 dan 172.31 gacha).",
            "Oktet qiymatini 255 dan katta yozish (masalan: 192.168.300.1 — noto'g'ri, maksimal 255)."
        ],
        "example": "127.0.0.1 (Loopback) | 169.254.x.x (APIPA - DHCP xatosi)"
    },
    "9. Subnetting, CIDR va VLSM Hisoblash": {
        "title": "9-Mavzu: Tarmoqlarni Bo'lish (Subnetting va CIDR)",
        "why": "IP manzillar isrof bo'lmasligi, tarmoq xavfsizligi oshishi va broadcast trafikni kamaytirish uchun katta tarmoqni kichik qismlarga bo'lish kerak.",
        "desc": "Subnet Mask IP manzilning qaysi qismi Tarmoq (Network), qaysi qismi Qurilma (Host) ekanini ajratib beradi.",
        "steps": [
            "1-qadam: Foydali xostlar soni formulasi: 2^h - 2 (bu yerda h = 32 - CIDR prefiks; -2 bu Network ID va Broadcast uchun).",
            "2-qadam: Blok qadami (Magic Number): 256 - oxirgi o'zgargan maska okteti.",
            "3-qadam: Birinchi IP = Network ID + 1; Oxirgi IP = Broadcast - 1."
        ],
        "syntax": "/24 -> 255.255.255.0   -> 254 xost (1 ta tarmoq)\n/25 -> 255.255.255.128 -> 126 xost (qadam: 128)\n/26 -> 255.255.255.192 -> 62 xost  (qadam: 64)\n/27 -> 255.255.255.224 -> 30 xost  (qadam: 32)\n/30 -> 255.255.255.252 -> 2 xost   (Router-to-Router link uchun)",
        "mistakes": [
            "Network ID yoki Broadcast manzilni kompyuterga IP qilib berishga urinish.",
            "Foydali xostlar sonini hisoblaganda 2 ni ayirishni unutish."
        ],
        "example": "192.168.1.68/26 -> Network: 192.168.1.64 | Broadcast: 192.168.1.127 | Xostlar: 62 ta"
    },
    "10. IPv6 Manzillash Asoslari": {
        "title": "10-Mavzu: IPv6 Arxitekturasi va Qisqartirish Qoidalari",
        "why": "IPv4 manzillar (4.3 milliard) tugab bo'lgani sababli zamonaviy mobil va IoT tarmoqlarda 128-bitli IPv6 standartiga o'tilmoqda.",
        "desc": "IPv6 — 128-bitli manzil bo'lib, ikki nuqta (:) bilan ajratilgan 8 ta 16-bitli guruhdan (hextet) iborat.",
        "steps": [
            "1-qadam: Har bir guruh boshidagi ortiqcha nollarni olib tashlash mumkin (0db8 -> db8, 0000 -> 0).",
            "2-qadam: Ketma-ket kelgan barcha nol guruhlarini bitta '::' belgisi bilan almashtirish mumkin (faqat 1 marta!).",
            "3-qadam: IPv6 da Broadcast yo'q — uning o'rniga Multicast ishlatiladi."
        ],
        "syntax": "To'liq: 2001:0db8:0000:0000:0000:ff00:0042:8329\nQisqa:  2001:db8::ff00:42:8329\nLoopback IPv6: ::1 | Link-Local prefiks: fe80::/10",
        "mistakes": [
            "Bitta IPv6 manzil ichida '::' belgisini ikki marta ishlatish (noaniqlik yuzaga keladi).",
            "IPv6 da ARP protokoli bor deb o'ylash (IPv6 da ARP o'rniga NDP — Neighbor Discovery Protocol ishlaydi)."
        ],
        "example": "IPv6 Loopback = ::1 | Global Unicast = 2000::/3"
    },
    "11. Marshrutlash (Routing): Static, RIP, OSPF, BGP": {
        "title": "11-Mavzu: Marshrutlash Protokollari va Yo'l Tanlash",
        "why": "Paketning Toshkentdagi kompyuterdan Londondagi serverga o'nlab routerlar orasidan eng optimal yo'l bilan yetib borishi uchun routing zarur.",
        "desc": "Routerlar paketni qayerga yuborishni Routing Table asosida hal qiladi. Yo'llar qo'lda (Static) yoki avtomatik (Dynamic) kiritiladi.",
        "steps": [
            "1-qadam: Static Routing — administrator tomonidan qo'lda yoziladi (kichik tarmoqlar va Default Route 0.0.0.0/0 uchun qulay).",
            "2-qadam: RIP (Distance Vector) — hop (sakrash) sonini sanaydi, maksimal 15 hop.",
            "3-qadam: OSPF (Link-State) — kanal tezligi (Cost) asosida Dijkstra algoritmi bilan eng qisqa yo'lni topadi. BGP — Internet provayderlararo (AS) asosiy protokol."
        ],
        "syntax": "Administrative Distance (Ishonchlilik darajasi - kichigi ustun):\nConnected: 0 | Static: 1 | EIGRP: 90 | OSPF: 110 | RIP: 120",
        "mistakes": [
            "RIP protokolini 20 ta routerli katta tarmoqda ishlatish (16-hopda paket tashlab yuboriladi).",
            "Default Gateway noto'g'ri ko'rsatilganda boshqa tarmoqqa chiqishni kutish."
        ],
        "example": "ip route 0.0.0.0 0.0.0.0 192.168.1.1  # Default Gateway marshruti"
    },
    "12. Ilova Protokollari, VLAN, NAT va Xavfsizlik": {
        "title": "12-Mavzu: DNS, DHCP, VLAN, NAT va Tarmoq Xavfsizligi",
        "why": "Korporativ va uy tarmoqlarining avtomatik ishlashi, internetga chiqish va kiberhujumlardan himoyalanish uchun eng muhim texnologiyalar.",
        "desc": "DHCP avtomatik IP tarqatadi, DNS domen nomlarini IP ga o'giradi, VLAN bitta Switch ni mantiqiy qismlarga ajratadi, NAT esa ichki IP larni tashqi IP ga o'giradi.",
        "steps": [
            "1-qadam: DHCP DORA jarayoni: Discover -> Offer -> Request -> Acknowledge.",
            "2-qadam: VLAN (802.1Q) bitta fizik Switch dagi portlarni mantiqiy izolyatsiya qiladi (masalan: VLAN 10 Buxgalteriya, VLAN 20 IT).",
            "3-qadam: PAT (Port Address Translation) bitta Public IP orqali minglab ichki kompyuterlarni internetga chiqaradi."
        ],
        "syntax": "DHCP DORA: Discover -> Offer -> Request -> Ack\nVLAN Trunking standarti: IEEE 802.1Q\nVPN shifrlash protokollari: IPsec, WireGuard, OpenVPN",
        "mistakes": [
            "Ikki xil VLAN dagi kompyuterlar Router yoki L3-Switch siz gaplasha oladi deb o'ylash.",
            "DNS ishlamay qolganda internet umuman o'chgan deb hisoblash (8.8.8.8 ga ping o'tsa, muammo faqat DNS da)."
        ],
        "example": "nslookup google.com  # DNS server ishini tekshirish"
    }
}

REFERENCE_GUIDE_DATA = {
    "1. OSI va TCP/IP Modellari To'liq Jadvali": {
        "badge": "Ma'lumotnoma • 1-bo'lim",
        "title": "OSI 7 Qatlami, PDU Birliklari, Protokollar va Qurilmalar",
        "intro": "Imtihon va amaliyotda eng ko'p so'raladigan OSI qatlamlari taqqoslama jadvali:",
        "table_headers": ["№", "OSI Qatlami", "PDU Birligi", "Protokollar", "Qurilmalar"],
        "table_rows": [
            ["7", "Application", "Data", "HTTP, HTTPS, DNS, DHCP, FTP, SMTP, SSH", "PC, Server, L7 Firewall"],
            ["6", "Presentation", "Data", "SSL/TLS, JPEG, MPEG, ASCII, UTF-8", "Gateway, Shifrlash modullari"],
            ["5", "Session", "Data", "NetBIOS, RPC, PPTP, SQL Session", "Gateway, Server"],
            ["4", "Transport", "Segment / Datagram", "TCP, UDP, SCTP", "Firewall, Load Balancer"],
            ["3", "Network", "Packet", "IPv4, IPv6, ICMP, OSPF, RIP, BGP, IPsec", "Router, Layer-3 Switch"],
            ["2", "Data Link", "Frame", "Ethernet (802.3), Wi-Fi (802.11), ARP, VLAN", "Switch, Bridge, NIC"],
            ["1", "Physical", "Bit", "UTP, Optik tola, Bluetooth, Radio to'lqin", "Hub, Repeater, Modem, Kabel"]
        ],
        "code": "Inkapsulyatsiya (Jo'natish): Data -> Segment -> Packet -> Frame -> Bit\nDeinkapsulyatsiya (Qabul): Bit -> Frame -> Packet -> Segment -> Data"
    },
    "2. Tarmoq Protokollari va Portlar Lug'ati": {
        "badge": "Ma'lumotnoma • 2-bo'lim",
        "title": "Eng Muhim TCP/UDP Port Raqamlari Jadvali",
        "intro": "Tarmoq muhandisi yoddan bilishi kerak bo'lgan standart xizmat portlari:",
        "table_headers": ["Port", "Transport", "Protokol", "Vazifasi"],
        "table_rows": [
            ["20 / 21", "TCP", "FTP", "Fayllarni uzatish (20-ma'lumot, 21-boshqaruv)"],
            ["22", "TCP", "SSH / SFTP", "Xavfsiz shifrlangan masofaviy boshqaruv"],
            ["23", "TCP", "Telnet", "Shifrlanmagan masofaviy terminal (xavfsiz emas)"],
            ["25", "TCP", "SMTP", "Elektron pochta xabarlarini jo'natish"],
            ["53", "UDP / TCP", "DNS", "Domen nomlarini (google.com) IP-manzilga o'girish"],
            ["67 / 68", "UDP", "DHCP", "Tarmoq qurilmalariga avtomatik IP-manzil berish"],
            ["69", "UDP", "TFTP", "Soddalashtirilgan fayl uzatish (parolsiz)"],
            ["80", "TCP", "HTTP", "Oddiy (shifrlanmagan) veb-sahifalar protokoli"],
            ["110 / 143", "TCP", "POP3 / IMAP", "Elektron pochta xabarlarini qabul qilish"],
            ["161 / 162", "UDP", "SNMP", "Tarmoq qurilmalarini monitoring qilish"],
            ["443", "TCP", "HTTPS", "SSL/TLS bilan shifrlangan xavfsiz veb-trafik"],
            ["3389", "TCP / UDP", "RDP", "Windows masofaviy ish stoli (Remote Desktop)"]
        ],
        "code": "netstat -ano   # Kompyuterda ochiq turgan portlarni ko'rish"
    },
    "3. IPv4 Subnetting va CIDR Tezkor Jadvali": {
        "badge": "Ma'lumotnoma • 3-bo'lim",
        "title": "CIDR Prefikslar, Subnet Mask va Xostlar Soni",
        "intro": "C sinf tarmoqlarini bo'lishda tezkor hisoblash jadvali:",
        "table_headers": ["CIDR", "Subnet Mask", "Wildcard Mask", "Jami IP", "Foydali Xostlar"],
        "table_rows": [
            ["/24", "255.255.255.0", "0.0.0.255", "256", "254"],
            ["/25", "255.255.255.128", "0.0.0.127", "128", "126"],
            ["/26", "255.255.255.192", "0.0.0.63", "64", "62"],
            ["/27", "255.255.255.224", "0.0.0.31", "32", "30"],
            ["/28", "255.255.255.240", "0.0.0.15", "16", "14"],
            ["/29", "255.255.255.248", "0.0.0.7", "8", "6"],
            ["/30", "255.255.255.252", "0.0.0.3", "4", "2"],
            ["/32", "255.255.255.255", "0.0.0.0", "1", "1 (Host Route)"]
        ],
        "code": "Formula: Foydali xostlar = 2^(32 - CIDR) - 2"
    },
    "4. Tarmoq Diagnostika Buyruqlari (CLI)": {
        "badge": "Ma'lumotnoma • 4-bo'lim",
        "title": "Windows va Linux Tarmoq Tekshiruv Buyruqlari",
        "intro": "Tarmoqdagi uzilish va nosozliklarni aniqlash uchun asosiy terminal buyruqlari:",
        "table_headers": ["Windows", "Linux / macOS", "Vazifasi"],
        "table_rows": [
            ["ipconfig /all", "ip addr / ifconfig", "IP, Subnet Mask, Gateway va MAC manzilni ko'rish"],
            ["ping 8.8.8.8", "ping -c 4 8.8.8.8", "ICMP orqali tugungacha aloqa va kechikishni (ms) tekshirish"],
            ["tracert google.com", "traceroute google.com", "Paket maqsadgacha qaysi routerlardan o'tishini ko'rish"],
            ["nslookup domain.uz", "dig / nslookup domain.uz", "DNS server qaysi IP manzilni qaytarayotganini tekshirish"],
            ["arp -a", "ip neigh / arp -n", "Lokal tarmoqdagi IP va MAC manzillar kesh jadvali"],
            ["netstat -an", "ss -tuln", "Faol ulanishlar va ochiq TCP/UDP portlarni ko'rish"],
            ["route print", "ip route", "Kompyuterning marshrutlash jadvalini ko'rish"]
        ],
        "code": "ipconfig /release && ipconfig /renew   # DHCP dan yangi IP olish"
    },
    "5. IEEE Standartlari (Ethernet va Wi-Fi)": {
        "badge": "Ma'lumotnoma • 5-bo'lim",
        "title": "Asosiy IEEE 802 Tarmoq Standartlari",
        "intro": "Simli va simsiz tarmoq texnologiyalarining xalqaro standartlari:",
        "table_headers": ["Standart", "Nomi", "Tezlik / Chastota"],
        "table_rows": [
            ["IEEE 802.3", "Ethernet (Simli LAN)", "10 Mbps – 400 Gbps (CSMA/CD)"],
            ["IEEE 802.1Q", "VLAN Tagging", "Bitta Trunk kabel orqali ko'p VLAN uzatish"],
            ["IEEE 802.11n (Wi-Fi 4)", "Simsiz LAN", "2.4 GHz / 5 GHz — 600 Mbps gacha"],
            ["IEEE 802.11ac (Wi-Fi 5)", "Simsiz LAN", "5 GHz — 3.5 Gbps gacha"],
            ["IEEE 802.11ax (Wi-Fi 6)", "Simsiz LAN", "2.4 GHz / 5 GHz — 9.6 Gbps gacha (OFDMA)"],
            ["IEEE 802.1X", "Port-based Auth", "Tarmoqqa ulanishda RADIUS autentifikatsiya"]
        ],
        "code": "Wi-Fi xavfsizlik protokollari: WEP (buzilgan) -> WPA -> WPA2 (AES) -> WPA3 (SAE)"
    },
    "6. Dinamik Marshrutlash Protokollari Taqqoslanishi": {
        "badge": "Ma'lumotnoma • 6-bo'lim",
        "title": "RIP, OSPF, EIGRP va BGP Xususiyatlari",
        "intro": "Ichki (IGP) va tashqi (EGP) marshrutlash protokollarining farqlari:",
        "table_headers": ["Protokol", "Turi", "Metrika", "AD Qiymati"],
        "table_rows": [
            ["RIPv2", "Distance Vector (IGP)", "Hop Count (maks. 15)", "120"],
            ["OSPF", "Link-State (IGP)", "Cost (100 Mbps / Bandwidth)", "110"],
            ["EIGRP", "Advanced Distance Vector", "Bandwidth + Delay", "90"],
            ["BGP", "Path Vector (EGP)", "AS-Path va Siyosatlar", "20 (eBGP) / 200 (iBGP)"]
        ],
        "code": "OSPF Router ID tanlash tartibi: 1. Qo'lda -> 2. Eng katta Loopback IP -> 3. Eng katta faol IP"
    }
}

DEFAULT_QUESTIONS = [
    ("1. Tarmoq Asoslari: PAN, LAN, MAN, WAN", "Bitta bino yoki ofis ichidagi yuqori tezlikdagi kompyuter tarmog'i qanday ataladi?", ["LAN", "WAN", "MAN", "PAN"], 0, "LAN"),
    ("1. Tarmoq Asoslari: PAN, LAN, MAN, WAN", "Bluetooth orqali 10 metrgacha masofada qurilmalarni bog'lovchi tarmoq turi qaysi?", ["PAN", "MAN", "WAN", "WLAN"], 0, "PAN"),
    ("2. Tarmoq Topologiyalari va Kabellar (UTP, Optik)", "UTP Cat5e va Cat6 mis kabellarining maksimal standart uzunligi necha metr?", ["100 metr", "500 metr", "50 metr", "1000 metr"], 0, "100 metr"),
    ("2. Tarmoq Topologiyalari va Kabellar (UTP, Optik)", "Barcha kompyuterlar bitta markaziy Switch ga ulanadigan topologiya qaysi?", ["Star (Yulduz)", "Bus (Shina)", "Ring (Halqa)", "Mesh (To'r)"], 0, "Star"),
    ("3. Tarmoq Qurilmalari: Hub, Switch, Router, Firewall", "MAC-manzillar jadvali (CAM Table) asosida kadrni faqat kerakli portga yuboruvchi qurilma qaysi?", ["Switch", "Hub", "Repeater", "Modem"], 0, "Switch"),
    ("3. Tarmoq Qurilmalari: Hub, Switch, Router, Firewall", "Turli IP tarmoqlarni o'zaro bog'laydigan va Broadcast domenlarni ajratadigan qurilma qaysi?", ["Router", "Hub", "Switch", "Repeater"], 0, "Router"),
    ("4. OSI Modeli (1-4 Qatlamlar va PDU)", "OSI modelining 3-qatlami (Network) ma'lumot birligi (PDU) nima deb ataladi?", ["Packet", "Frame", "Segment", "Bit"], 0, "Packet"),
    ("4. OSI Modeli (1-4 Qatlamlar va PDU)", "OSI modelining 2-qatlami (Data Link) ma'lumot birligi (PDU) nima?", ["Frame", "Packet", "Segment", "Data"], 0, "Frame"),
    ("5. OSI Modeli (5-7 Qatlamlar) va TCP/IP", "Ma'lumotlarni shifrlash (SSL/TLS) va siqish OSI modelining qaysi qatlamida bajariladi?", ["Presentation (6-qatlam)", "Session (5-qatlam)", "Network (3-qatlam)", "Physical (1-qatlam)"], 0, "Presentation"),
    ("6. Transport Protokollari: TCP vs UDP va Portlar", "HTTPS protokoli standart holatda qaysi port raqamidan foydalanadi?", ["443", "80", "22", "53"], 0, "443"),
    ("6. Transport Protokollari: TCP vs UDP va Portlar", "SSH (xavfsiz masofaviy boshqaruv) protokoli qaysi TCP portda ishlaydi?", ["22", "23", "21", "25"], 0, "22"),
    ("6. Transport Protokollari: TCP vs UDP va Portlar", "Domen nomlarini IP-manzilga aylantiruvchi DNS xizmati qaysi portdan foydalanadi?", ["53", "67", "80", "110"], 0, "53"),
    ("7. MAC-manzil, Ethernet va ARP Protokoli", "IP-manzil ma'lum bo'lganda qurilmaning MAC-manzilini aniqlovchi protokol qaysi?", ["ARP", "DNS", "DHCP", "ICMP"], 0, "ARP"),
    ("7. MAC-manzil, Ethernet va ARP Protokoli", "Standart MAC-manzil nechta bitdan iborat?", ["48 bit", "32 bit", "64 bit", "128 bit"], 0, "48 bit"),
    ("8. IPv4 Manzillash: Sinflar, Private/Public IP", "Quyidagilardan qaysi biri Private (ichki) IP-manzil hisoblanadi?", ["192.168.10.5", "8.8.8.8", "172.32.1.1", "11.0.0.1"], 0, "192.168.10.5"),
    ("8. IPv4 Manzillash: Sinflar, Private/Public IP", "DHCP server topilmaganda Windows kompyuter oladigan APIPA manzil diapazoni qaysi?", ["169.254.0.0/16", "127.0.0.0/8", "192.168.0.0/16", "10.0.0.0/8"], 0, "169.254.0.0/16"),
    ("9. Subnetting, CIDR va VLSM Hisoblash", "/26 prefiksli tarmoqda nechta foydali xost (kompyuter) manzili mavjud?", ["62", "64", "30", "126"], 0, "62"),
    ("9. Subnetting, CIDR va VLSM Hisoblash", "/30 prefiksli tarmoqning Subnet Mask ko'rinishi qanday?", ["255.255.255.252", "255.255.255.248", "255.255.255.240", "255.255.255.192"], 0, "255.255.255.252"),
    ("10. IPv6 Manzillash Asoslari", "IPv6 manzili necha bit uzunlikka ega?", ["128 bit", "32 bit", "64 bit", "48 bit"], 0, "128 bit"),
    ("10. IPv6 Manzillash Asoslari", "IPv6 da Loopback (o'zini-o'zi tekshirish) manzili qanday yoziladi?", ["::1", "127.0.0.1", "fe80::1", "::0"], 0, "::1"),
    ("11. Marshrutlash (Routing): Static, RIP, OSPF, BGP", "OSPF marshrutlash protokolining standart Administrative Distance (AD) qiymati nechaga teng?", ["110", "120", "90", "1"], 0, "110"),
    ("11. Marshrutlash (Routing): Static, RIP, OSPF, BGP", "RIP protokolida paket o'tishi mumkin bo'lgan maksimal hop (router) soni nechta?", ["15", "16", "30", "255"], 0, "15"),
    ("12. Ilova Protokollari, VLAN, NAT va Xavfsizlik", "DHCP serverdan IP-manzil olish bosqichlarining to'g'ri ketma-ketligi qaysi?", ["Discover, Offer, Request, Ack", "Offer, Discover, Ack, Request", "Request, Offer, Discover, Ack", "SYN, SYN-ACK, ACK, FIN"], 0, "DORA"),
    ("12. Ilova Protokollari, VLAN, NAT va Xavfsizlik", "Switch portlarida VLAN teglarini uzatish (Trunking) uchun qaysi IEEE standarti ishlatiladi?", ["IEEE 802.1Q", "IEEE 802.11", "IEEE 802.3", "IEEE 802.1X"], 0, "IEEE 802.1Q")
]

QUESTIONS_BY_TOPIC = {t: [] for t in TOPICS}
ALL_QUESTIONS = []

def clean_question_text(text: str) -> str:
    cleaned = (text or "").strip()
    while True:
        new_cleaned = re.sub(
            r"^(?:savol\s*)?(?:\[\s*#?\d+\s*\]|\(\s*#?\d+\s*\)|#?\d+)\s*[\.\)\:\-\]]*\s*",
            "",
            cleaned,
            flags=re.IGNORECASE
        ).strip()
        if new_cleaned == cleaned:
            break
        cleaned = new_cleaned
    return cleaned

def load_questions():
    global QUESTIONS_BY_TOPIC, ALL_QUESTIONS
    QUESTIONS_BY_TOPIC = {t: [] for t in TOPICS}
    ALL_QUESTIONS = []
    if os.path.exists(QUESTIONS_FILE):
        with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:
            for line in f:
                parts = line.rstrip("\n").split("|")
                if len(parts) >= 8:
                    try:
                        corr_idx = int(parts[6])
                        if corr_idx not in (0, 1, 2, 3):
                            corr_idx = 0
                    except ValueError:
                        corr_idx = 0
                    q_obj = {
                        "topic": parts[0],
                        "question": clean_question_text(parts[1]),
                        "options": [parts[2], parts[3], parts[4], parts[5]],
                        "correct": corr_idx,
                        "sql_answer": parts[7]
                    }
                    if parts[0] in QUESTIONS_BY_TOPIC:
                        QUESTIONS_BY_TOPIC[parts[0]].append(q_obj)
                    ALL_QUESTIONS.append(q_obj)

    if not ALL_QUESTIONS:
        for t, q, opts, corr, ans in DEFAULT_QUESTIONS:
            q_obj = {
                "topic": t,
                "question": clean_question_text(q),
                "options": opts,
                "correct": corr,
                "sql_answer": ans
            }
            if t in QUESTIONS_BY_TOPIC:
                QUESTIONS_BY_TOPIC[t].append(q_obj)
            ALL_QUESTIONS.append(q_obj)

load_questions()

def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS admin_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            login TEXT NOT NULL,
            password TEXT NOT NULL
        );
    """)
    row = cur.execute("SELECT * FROM admin_settings WHERE id = 1").fetchone()
    if not row:
        default_login = os.environ.get("TEACHER_LOGIN", "admin")
        default_pass = os.environ.get("TEACHER_PASSWORD", "12345")
        cur.execute("INSERT INTO admin_settings (id, login, password) VALUES (1, ?, ?)", (default_login, default_pass))

    cur.execute("""
        CREATE TABLE IF NOT EXISTS game_rooms (
            room_code TEXT PRIMARY KEY,
            host_name TEXT NOT NULL,
            mode TEXT NOT NULL,
            count INTEGER NOT NULL,
            time_mode TEXT NOT NULL DEFAULT 'per_q',
            time_sec INTEGER NOT NULL DEFAULT 30,
            questions_json TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'waiting',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    cols = [r["name"] for r in cur.execute("PRAGMA table_info(game_rooms)").fetchall()]
    if "time_mode" not in cols:
        cur.execute("ALTER TABLE game_rooms ADD COLUMN time_mode TEXT NOT NULL DEFAULT 'per_q'")
    if "time_sec" not in cols:
        cur.execute("ALTER TABLE game_rooms ADD COLUMN time_sec INTEGER NOT NULL DEFAULT 30")
    if "created_at" not in cols:
        cur.execute("ALTER TABLE game_rooms ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS room_players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_code TEXT NOT NULL,
            player_name TEXT NOT NULL,
            correct_count INTEGER NOT NULL DEFAULT 0,
            wrong_count INTEGER NOT NULL DEFAULT 0,
            score INTEGER NOT NULL DEFAULT 0,
            total_time_sec INTEGER NOT NULL DEFAULT 0,
            current_q INTEGER NOT NULL DEFAULT 0,
            finished INTEGER NOT NULL DEFAULT 0,
            details_json TEXT NOT NULL DEFAULT '[]',
            UNIQUE(room_code, player_name)
        );
    """)
    conn.commit()
    conn.close()

init_db()

@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "ok", "questions_loaded": len(ALL_QUESTIONS)}), 200

@app.route("/api/teacher/status", methods=["GET"])
def api_teacher_status():
    return jsonify({"authenticated": bool(session.get("is_teacher"))})

@app.route("/api/teacher/login", methods=["POST"])
def api_teacher_login():
    data = request.get_json(force=True)
    login = (data.get("login") or "").strip()
    password = (data.get("password") or "").strip()
    conn = get_db()
    row = conn.execute("SELECT login, password FROM admin_settings WHERE id = 1").fetchone()
    conn.close()
    if row and login == row["login"] and password == row["password"]:
        session["is_teacher"] = True
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "Login yoki parol noto'g'ri!"})

@app.route("/api/teacher/change_credentials", methods=["POST"])
def api_teacher_change_credentials():
    if not session.get("is_teacher"):
        return jsonify({"ok": False, "error": "Avval tizimga kiring!"}), 403
    data = request.get_json(force=True)
    new_login = (data.get("new_login") or "").strip()
    new_password = (data.get("new_password") or "").strip()
    if len(new_login) < 3 or len(new_password) < 4:
        return jsonify({"ok": False, "error": "Yangi login kamida 3 ta, parol kamida 4 ta belgidan iborat bo'lsin!"})
    conn = get_db()
    conn.execute("UPDATE admin_settings SET login = ?, password = ? WHERE id = 1", (new_login, new_password))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})

@app.route("/api/teacher/logout", methods=["POST"])
def api_teacher_logout():
    session.pop("is_teacher", None)
    return jsonify({"ok": True})

@app.route("/api/calc_subnet", methods=["POST"])
def api_calc_subnet():
    data = request.get_json(force=True)
    raw = (data.get("cidr_input") or "").strip()
    m = re.match(r"^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})\s*/\s*(\d{1,2})$", raw)
    if not m:
        return jsonify({"ok": False, "error": "Format noto'g'ri! Masalan: 192.168.10.68/26 ko'rinishida kiriting."})
    octets = [int(m.group(i)) for i in range(1, 5)]
    prefix = int(m.group(5))
    if any(o < 0 or o > 255 for o in octets) or prefix < 0 or prefix > 32:
        return jsonify({"ok": False, "error": "IP oktetlari 0..255 oralig'ida, prefiks esa 0..32 oralig'ida bo'lishi kerak!"})

    ip_int = (octets[0] << 24) | (octets[1] << 16) | (octets[2] << 8) | octets[3]
    mask_int = (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF if prefix > 0 else 0
    net_int = ip_int & mask_int
    bcast_int = net_int | (~mask_int & 0xFFFFFFFF)

    def int_to_ip(val):
        return ".".join(str((val >> shift) & 255) for shift in (24, 16, 8, 0))

    def int_to_bin(val):
        return ".".join(f"{(val >> shift) & 255:08b}" for shift in (24, 16, 8, 0))

    total_ips = 2 ** (32 - prefix)
    usable_hosts = max(0, total_ips - 2) if prefix < 31 else (2 if prefix == 31 else 1)
    first_host = int_to_ip(net_int + 1) if prefix < 31 else int_to_ip(net_int)
    last_host = int_to_ip(bcast_int - 1) if prefix < 31 else int_to_ip(bcast_int)

    first_oct = octets[0]
    ip_class = "A" if first_oct <= 126 else ("B" if first_oct <= 191 else ("C" if first_oct <= 223 else "D/E"))
    is_private = (
        octets[0] == 10 or
        (octets[0] == 172 and 16 <= octets[1] <= 31) or
        (octets[0] == 192 and octets[1] == 168)
    )

    return jsonify({
        "ok": True,
        "ip": int_to_ip(ip_int),
        "prefix": prefix,
        "mask": int_to_ip(mask_int),
        "wildcard": int_to_ip(~mask_int & 0xFFFFFFFF),
        "network": int_to_ip(net_int),
        "broadcast": int_to_ip(bcast_int),
        "first_host": first_host,
        "last_host": last_host,
        "usable_hosts": usable_hosts,
        "ip_binary": int_to_bin(ip_int),
        "mask_binary": int_to_bin(mask_int),
        "ip_class": ip_class,
        "ip_type": "Private (Ichki)" if is_private else "Public (Tashqi)"
    })

def build_typing_blanks(ans_text: str):
    typing_prompts = [
        (["HTTPS protokoli standart holatda ", " portida ishlaydi."], ["443"]),
        (["SSH xavfsiz ulanish protokoli ", " TCP portidan foydalanadi."], ["22"]),
        (["Domen nomlarini IP-manzilga o'giruvchi ", " xizmati ", " portida ishlaydi."], ["DNS", "53"]),
        (["OSI modelining 3-qatlami (Network) ma'lumot birligi ", " deb ataladi."], ["PACKET"]),
        (["OSI modelining 2-qatlami (Data Link) ma'lumot birligi ", " deb ataladi."], ["FRAME"]),
        (["IP-manzil orqali qurilmaning fizik MAC-manzilini topuvchi protokol ", " hisoblanadi."], ["ARP"]),
        (["TCP ulanish o'rnatishda 3-Way Handshake: SYN -> ", " -> ACK ketma-ketligidan foydalanadi."], ["SYN-ACK"]),
        (["DHCP serverdan IP olish bosqichlari: Discover -> ", " -> Request -> ", "."], ["OFFER", "ACK"]),
        (["IPv6 manzili jami ", " bit uzunlikka ega va Loopback manzili ", " ko'rinishida yoziladi."], ["128", "::1"]),
        (["Switch portlarida VLAN teglarini uzatish uchun IEEE ", " standarti qo'llaniladi."], ["802.1Q"])
    ]
    parts, answers = random.choice(typing_prompts)
    return {"parts": parts, "answers": answers}

def build_bug_fixer_item():
    bugs = [
        ("IPv4 manzil noto'g'ri yozilgan (oktet 255 dan oshgan): 192.168.300.15 -> To'g'ri maksimal oktet qilib yozing (300 o'rniga 254):", "192.168.254.15"),
        ("T568B kabel siqish standartida 1-sim noto'g'ri yozilgan: Qora -> To'g'ri rang nomini yozing:", "Oq-Zarg'aldoq"),
        ("HTTPS porti xato ko'rsatilgan: 80 -> Shifrlangan HTTPS portini yozing:", "443"),
        ("IPv6 Loopback manzili xato yozilgan: 127.0.0.1 -> IPv6 Loopback manzilini yozing:", "::1"),
        ("OSPF Administrative Distance qiymati xato: 120 -> To'g'ri OSPF AD qiymatini yozing:", "110"),
        ("DNS port raqami xato ko'rsatilgan: 25 -> To'g'ri DNS portini yozing:", "53"),
        ("SSH port raqami xato ko'rsatilgan: 23 -> To'g'ri SSH portini yozing:", "22"),
        ("MAC-manzil bit uzunligi xato: 32 -> To'g'ri bit sonini yozing:", "48")
    ]
    return random.choice(bugs)

def build_packet_simulator():
    scenarios = [
        {
            "title": "Subnetting Hisobi",
            "headers": ["Parametr", "Qiymat"],
            "rows": [
                ["IP-manzil va Prefiks", "192.168.10.68 / 26"],
                ["Subnet Mask", "255.255.255.192"],
                ["Tarmoq qadami (Block Size)", "64"]
            ],
            "query": "Ushbu tarmoqning Network ID manzili qaysi?",
            "answer": "192.168.10.64",
            "options": ["192.168.10.0", "192.168.10.64", "192.168.10.128", "192.168.10.127"]
        },
        {
            "title": "OSPF Marshrut Tanlash (Eng kam Cost)",
            "headers": ["Marshrut Yo'li", "Kanal Tezligi", "Umumiy OSPF Cost"],
            "rows": [
                ["R1 -> R2 -> R4", "100 Mbps + 100 Mbps", "20"],
                ["R1 -> R3 -> R4", "1 Gbps + 1 Gbps", "2"],
                ["R1 -> R5 -> R6 -> R4", "10 Mbps + 100 Mbps + 1 Gbps", "111"]
            ],
            "query": "OSPF protokoli paketni R4 ga yetkazish uchun qaysi yo'lni tanlaydi?",
            "answer": "R1 -> R3 -> R4",
            "options": ["R1 -> R2 -> R4", "R1 -> R3 -> R4", "R1 -> R5 -> R6 -> R4", "Barchasini teng tanlaydi"]
        },
        {
            "title": "Switch CAM (MAC) Jadvali",
            "headers": ["Port", "MAC-manzil", "VLAN"],
            "rows": [
                ["Fa0/1", "AA:AA:AA:11:11:11", "VLAN 10"],
                ["Fa0/2", "BB:BB:BB:22:22:22", "VLAN 10"],
                ["Fa0/3", "CC:CC:CC:33:33:33", "VLAN 20"]
            ],
            "query": "Fa0/1 portdan BB:BB:BB:22:22:22 manziliga yuborilgan kadr qaysi portga chiqadi?",
            "answer": "Fa0/2",
            "options": ["Fa0/2", "Fa0/3", "Barcha portlarga", "Tashlab yuboriladi"]
        },
        {
            "title": "CIDR Xostlar Sig'imi",
            "headers": ["Filial", "Kerakli kompyuterlar soni", "Ajratilgan Prefiks"],
            "rows": [
                ["Bosh ofis", "50 ta kompyuter", "/26"],
                ["Sotuv bo'limi", "25 ta kompyuter", "/27"],
                ["Router-Router link", "2 ta interfeys", "/30"]
            ],
            "query": "/27 prefiksli Sotuv bo'limida maksimal nechta foydali xost IP bo'ladi?",
            "answer": "30",
            "options": ["30", "32", "62", "14"]
        },
        {
            "title": "Firewall ACL Filtrlash",
            "headers": ["Qoida №", "Harakat", "Protokol / Port", "Manba"],
            "rows": [
                ["10", "DENY", "TCP 23 (Telnet)", "ANY"],
                ["20", "PERMIT", "TCP 22 (SSH)", "192.168.1.0/24"],
                ["30", "PERMIT", "TCP 443 (HTTPS)", "ANY"]
            ],
            "query": "192.168.1.50 kompyuteri 23-port (Telnet) orqali ulansa nima sodir bo'ladi?",
            "answer": "Bloklanadi (DENY)",
            "options": ["Bloklanadi (DENY)", "Ruxsat beriladi (PERMIT)", "SSH ga o'tkaziladi", "Port 443 ga yo'naltiriladi"]
        }
    ]
    item = random.choice(scenarios)
    opts = list(item["options"])
    random.shuffle(opts)
    return {
        "title": item["title"],
        "headers": item["headers"],
        "rows": item["rows"],
        "query": item["query"],
        "answer": item["answer"],
        "options": opts
    }

def build_match_pairs():
    all_pairs = [
        ("HTTP (Port 80)", "Shifrlanmagan veb-sahifalarni uzatish protokoli"),
        ("HTTPS (Port 443)", "SSL/TLS bilan shifrlangan xavfsiz veb-aloqa"),
        ("DNS (Port 53)", "Domen nomlarini IP-manzilga o'girish xizmati"),
        ("DHCP (Port 67/68)", "Qurilmalarga avtomatik IP-manzil tarqatish"),
        ("SSH (Port 22)", "Shifrlangan masofaviy terminal boshqaruvi"),
        ("ARP Protokoli", "IP-manzil orqali lokal MAC-manzilni aniqlash"),
        ("Switch (L2)", "MAC-manzillar jadvali asosida kadr yo'naltiradi"),
        ("Router (L3)", "IP-manzillar va Routing Table asosida paket uzatadi"),
        ("IEEE 802.1Q", "Trunk portlarda VLAN teglarini qo'shish standarti"),
        ("ICMP (Ping)", "Tarmoq tugunlari mavjudligini va kechikishni tekshiradi")
    ]
    chosen = random.sample(all_pairs, 4)
    left = [{"id": i, "code": p[0]} for i, p in enumerate(chosen)]
    right = [{"id": i, "desc": p[1]} for i, p in enumerate(chosen)]
    random.shuffle(right)
    return {"left": left, "right": right}

def generate_question_pack(selected_topics, count):
    pool = []
    for t in selected_topics:
        pool.extend(QUESTIONS_BY_TOPIC.get(t, []))
    if not pool:
        pool = ALL_QUESTIONS
    if not pool:
        return []

    if len(pool) >= count:
        chosen = random.sample(pool, count)
    else:
        chosen = [random.choice(pool) for _ in range(count)]

    result = []
    for q in chosen:
        net_ans = q["sql_answer"]
        clean_q = clean_question_text(q["question"])
        typing_data = build_typing_blanks(net_ans)

        block_templates = [
            ("OSI modelining 3-qatlami (Network) ma'lumot birligi: ________", "Packet", ["Packet", "Frame", "Segment", "Bit"]),
            ("Xavfsiz shifrlangan masofaviy boshqaruv protokoli: ________ (Port 22)", "SSH", ["SSH", "Telnet", "FTP", "SMTP"]),
            ("Domen nomlarini IP-manzilga o'giruvchi xizmat: ________ (Port 53)", "DNS", ["DNS", "DHCP", "ARP", "ICMP"]),
            ("DHCP server topilmaganda olinadigan avtomatik IP diapazoni: ________", "169.254.0.0/16", ["169.254.0.0/16", "127.0.0.1", "192.168.1.0/24", "8.8.8.8"]),
            ("Switch larda VLAN larni bitta kabeldan o'tkazish standarti: ________", "IEEE 802.1Q", ["IEEE 802.1Q", "IEEE 802.11", "TCP/IP", "CSMA/CD"]),
            ("/26 prefiksli tarmoqda foydali xostlar soni: ________ ta", "62", ["62", "64", "30", "126"])
        ]
        b_text, b_ans, b_opts = random.choice(block_templates)
        b_opts_shuffled = list(b_opts)
        random.shuffle(b_opts_shuffled)

        bug_prompt, bug_fix_ans = build_bug_fixer_item()

        is_true_stmt = random.choice([True, False])
        shown_tf_ans = net_ans if is_true_stmt else q["options"][(q["correct"] + 1) % 4]

        result.append({
            "topic": q["topic"],
            "question": clean_q,
            "options": q["options"],
            "correct": q["correct"],
            "sql_answer": net_ans,
            "typing_parts": typing_data["parts"],
            "typing_answers": typing_data["answers"],
            "blanked_sql": b_text,
            "blank_answer": b_ans,
            "blank_options": b_opts_shuffled,
            "buggy_prompt": bug_prompt,
            "buggy_answer": bug_fix_ans,
            "sim": build_packet_simulator(),
            "match": build_match_pairs(),
            "tf_sql": shown_tf_ans,
            "tf_is_true": is_true_stmt
        })
    return result

@app.route("/api/questions", methods=["POST"])
def api_questions():
    data = request.get_json(force=True)
    selected_topics = data.get("topics") or TOPICS
    try:
        count = int(data.get("count", 10))
    except Exception:
        count = 10
    count = max(1, min(100, count))
    qs = generate_question_pack(selected_topics, count)
    return jsonify({"questions": qs, "total_in_db": len(ALL_QUESTIONS)})

@app.route("/api/add_question", methods=["POST"])
def api_add_question():
    if not session.get("is_teacher"):
        return jsonify({"ok": False, "error": "Ruxsat yo'q! Avval Kirish bo'limidan login va parol bilan kiring."}), 403

    data = request.get_json(force=True)
    topic = data.get("topic") if data.get("topic") in TOPICS else TOPICS[0]
    question = clean_question_text(data.get("question") or "")
    opts = [
        (data.get("opt_a") or "").strip(),
        (data.get("opt_b") or "").strip(),
        (data.get("opt_c") or "").strip(),
        (data.get("opt_d") or "").strip(),
    ]
    correct = int(data.get("correct", 0))
    if not question or any(not o for o in opts):
        return jsonify({"ok": False, "error": "Savol va barcha 4 ta variantni to'ldiring!"})
    net_ans = opts[correct]
    line = f"{topic}|{question}|{opts[0]}|{opts[1]}|{opts[2]}|{opts[3]}|{correct}|{net_ans}\n"
    with open(QUESTIONS_FILE, "a", encoding="utf-8") as f:
        f.write(line)
    q_obj = {"topic": topic, "question": question, "options": opts, "correct": correct, "sql_answer": net_ans}
    QUESTIONS_BY_TOPIC[topic].append(q_obj)
    ALL_QUESTIONS.append(q_obj)
    return jsonify({"ok": True, "total": len(ALL_QUESTIONS)})

def gen_room_code():
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

@app.route("/api/room/create", methods=["POST"])
def api_room_create():
    data = request.get_json(force=True)
    host_name = (data.get("host_name") or "Admin").strip()[:30] or "Admin"
    mode = data.get("mode") or "classic_test"
    selected_topics = data.get("topics") or TOPICS
    count = max(1, min(100, int(data.get("count", 10))))
    time_mode = data.get("time_mode") if data.get("time_mode") in ("per_q", "total") else "per_q"
    time_sec = max(5, min(7200, int(data.get("time_sec", 30))))

    questions_pack = generate_question_pack(selected_topics, count)
    if not questions_pack:
        return jsonify({"ok": False, "error": "Tanlangan mavzularda savollar topilmadi!"})

    conn = get_db()
    cur = conn.cursor()
    code = gen_room_code()
    while cur.execute("SELECT 1 FROM game_rooms WHERE room_code = ?", (code,)).fetchone():
        code = gen_room_code()

    cur.execute(
        "INSERT INTO game_rooms (room_code, host_name, mode, count, time_mode, time_sec, questions_json, status) VALUES (?, ?, ?, ?, ?, ?, ?, 'waiting')",
        (code, host_name, mode, count, time_mode, time_sec, json.dumps(questions_pack, ensure_ascii=False))
    )
    conn.commit()
    conn.close()
    return jsonify({
        "ok": True,
        "room_code": code,
        "host_name": host_name,
        "mode": mode,
        "count": count,
        "time_mode": time_mode,
        "time_sec": time_sec,
        "status": "waiting"
    })

@app.route("/api/room/start", methods=["POST"])
def api_room_start():
    data = request.get_json(force=True)
    code = (data.get("room_code") or "").strip().upper()
    conn = get_db()
    conn.execute("UPDATE game_rooms SET status = 'active' WHERE room_code = ?", (code,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})

@app.route("/api/room/close", methods=["POST"])
def api_room_close():
    data = request.get_json(force=True)
    code = (data.get("room_code") or "").strip().upper()
    conn = get_db()
    conn.execute("UPDATE game_rooms SET status = 'closed' WHERE room_code = ?", (code,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})

@app.route("/api/room/join", methods=["POST"])
def api_room_join():
    data = request.get_json(force=True)
    code = (data.get("room_code") or "").strip().upper()
    player_name = (data.get("player_name") or "").strip()[:35]
    if not code or not player_name:
        return jsonify({"ok": False, "error": "Xona kodi va ism-familiyangizni kiriting!"})

    conn = get_db()
    cur = conn.cursor()
    room = cur.execute("SELECT * FROM game_rooms WHERE room_code = ?", (code,)).fetchone()
    if not room:
        conn.close()
        return jsonify({"ok": False, "error": "Bunday xona kodi topilmadi!"})
    if room["status"] == "closed":
        conn.close()
        return jsonify({"ok": False, "error": "Bu xona yakunlangan!"})

    existing = cur.execute("SELECT * FROM room_players WHERE room_code = ? AND player_name = ?", (code, player_name)).fetchone()
    if not existing:
        cur.execute(
            "INSERT INTO room_players (room_code, player_name, correct_count, wrong_count, score, total_time_sec, current_q, finished, details_json) VALUES (?, ?, 0, 0, 0, 0, 0, 0, '[]')",
            (code, player_name)
        )
        conn.commit()

    questions_pack = json.loads(room["questions_json"])
    conn.close()
    return jsonify({
        "ok": True,
        "room_code": code,
        "player_name": player_name,
        "status": room["status"],
        "mode": room["mode"],
        "count": room["count"],
        "time_mode": room["time_mode"],
        "time_sec": room["time_sec"],
        "questions": questions_pack
    })

@app.route("/api/room/report", methods=["POST"])
def api_room_report():
    data = request.get_json(force=True)
    code = (data.get("room_code") or "").strip().upper()
    player_name = (data.get("player_name") or "").strip()
    is_correct = bool(data.get("is_correct"))
    spent_sec = max(0, int(data.get("spent_sec", 0)))
    q_text = clean_question_text(data.get("q_text") or "")
    current_q = int(data.get("current_q", 0))
    finished = 1 if data.get("finished") else 0

    if not code or not player_name:
        return jsonify({"ok": False})

    conn = get_db()
    cur = conn.cursor()
    row = cur.execute("SELECT details_json FROM room_players WHERE room_code = ? AND player_name = ?", (code, player_name)).fetchone()
    if not row:
        conn.close()
        return jsonify({"ok": False})

    details = json.loads(row["details_json"] or "[]")
    if q_text:
        details.append({
            "question": q_text,
            "is_correct": is_correct,
            "spent_sec": spent_sec
        })

    if is_correct:
        cur.execute("""
            UPDATE room_players
            SET correct_count = correct_count + 1,
                score = score + 10,
                total_time_sec = total_time_sec + ?,
                current_q = ?,
                finished = CASE WHEN finished = 1 THEN 1 ELSE ? END,
                details_json = ?
            WHERE room_code = ? AND player_name = ?
        """, (spent_sec, current_q, finished, json.dumps(details, ensure_ascii=False), code, player_name))
    else:
        cur.execute("""
            UPDATE room_players
            SET wrong_count = wrong_count + 1,
                total_time_sec = total_time_sec + ?,
                current_q = ?,
                finished = CASE WHEN finished = 1 THEN 1 ELSE ? END,
                details_json = ?
            WHERE room_code = ? AND player_name = ?
        """, (spent_sec, current_q, finished, json.dumps(details, ensure_ascii=False), code, player_name))

    conn.commit()
    conn.close()
    return jsonify({"ok": True})

@app.route("/api/room/stats/<room_code>", methods=["GET"])
def api_room_stats(room_code):
    code = room_code.strip().upper()
    conn = get_db()
    cur = conn.cursor()
    room = cur.execute("SELECT * FROM game_rooms WHERE room_code = ?", (code,)).fetchone()
    if not room:
        conn.close()
        return jsonify({"ok": False, "error": "Xona topilmadi"})

    rows = cur.execute("""
        SELECT player_name, correct_count, wrong_count, score, total_time_sec, current_q, finished, details_json
        FROM room_players
        WHERE room_code = ?
        ORDER BY score DESC, correct_count DESC, total_time_sec ASC, wrong_count ASC, id ASC
    """, (code,)).fetchall()
    conn.close()

    leaderboard = []
    for idx, r in enumerate(rows, 1):
        leaderboard.append({
            "rank": idx,
            "player_name": r["player_name"],
            "correct_count": r["correct_count"],
            "wrong_count": r["wrong_count"],
            "score": r["score"],
            "total_time_sec": r["total_time_sec"],
            "current_q": r["current_q"],
            "finished": bool(r["finished"]),
            "details": json.loads(r["details_json"] or "[]")
        })

    return jsonify({
        "ok": True,
        "room_code": code,
        "status": room["status"],
        "mode": room["mode"],
        "time_mode": room["time_mode"],
        "time_sec": room["time_sec"],
        "total_questions": room["count"],
        "players_count": len(leaderboard),
        "leaderboard": leaderboard
    })

@app.route("/api/rooms/history", methods=["GET"])
def api_rooms_history():
    conn = get_db()
    rows = conn.execute("""
        SELECT r.room_code, r.mode, r.count, r.time_mode, r.time_sec, r.status, r.created_at,
               (SELECT COUNT(*) FROM room_players p WHERE p.room_code = r.room_code) AS players_count
        FROM game_rooms r
        ORDER BY r.created_at DESC
        LIMIT 30
    """).fetchall()
    conn.close()
    return jsonify({
        "ok": True,
        "rooms": [dict(r) for r in rows]
    })

HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>NetMaster Studio — Kompyuter Tarmoqlari Platformasi</title>
<style>
  :root {
    --bg-main: #060b19;
    --bg-card: #0d152a;
    --bg-panel: #131e3a;
    --bg-input: #091022;
    --border: #1e2d52;
    --primary: #3b82f6;
    --accent: #10b981;
    --danger: #ef4444;
    --warning: #f59e0b;
    --text-main: #f1f5f9;
    --text-muted: #94a3b8;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
  body { background: radial-gradient(circle at top right, #0f1c3f, var(--bg-main) 55%); color: var(--text-main); min-height: 100vh; padding-bottom: 40px; }
  .container { max-width: 1380px; margin: 0 auto; padding: 16px; }

  .topbar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; background: rgba(13, 21, 42, 0.92); backdrop-filter: blur(12px); border: 1px solid var(--border); border-radius: 18px; padding: 14px 18px; margin-bottom: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.35); }
  .brand { display: flex; align-items: center; gap: 12px; }
  .logo-badge { width: 42px; height: 42px; border-radius: 12px; background: linear-gradient(135deg, #0ea5e9, #10b981); display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 16px; color: #fff; box-shadow: 0 4px 15px rgba(16,185,129,0.4); }
  .brand h1 { font-size: 18px; font-weight: 700; letter-spacing: -0.3px; }
  .brand span { font-size: 11.5px; color: var(--text-muted); display: block; margin-top: 2px; }

  .nav-tabs { display: flex; flex-wrap: wrap; gap: 7px; }
  .nav-btn { background: var(--bg-panel); color: var(--text-muted); border: 1px solid var(--border); padding: 9px 13px; border-radius: 12px; font-size: 13px; font-weight: 600; cursor: pointer; transition: all 0.2s ease; display: flex; align-items: center; gap: 6px; }
  .nav-btn:hover { color: #fff; border-color: var(--primary); transform: translateY(-1px); }
  .nav-btn.active { background: linear-gradient(135deg, #2563eb, #1d4ed8); color: #fff; border-color: #3b82f6; box-shadow: 0 4px 15px rgba(37,99,235,0.4); }

  .section { display: none; animation: fadeIn 0.25s ease; }
  .section.active { display: block; }
  @keyframes fadeIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: translateY(0); } }

  .card { background: var(--bg-card); border: 1px solid var(--border); border-radius: 18px; padding: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.25); }
  .card-title { font-size: 18px; font-weight: 700; margin-bottom: 6px; display: flex; align-items: center; gap: 8px; }
  .card-sub { font-size: 13px; color: var(--text-muted); margin-bottom: 16px; }

  .split-layout { display: grid; grid-template-columns: 320px 1fr; gap: 18px; }
  .topic-menu { display: flex; flex-direction: column; gap: 8px; max-height: 75vh; overflow-y: auto; padding-right: 4px; }
  .topic-item { text-align: left; background: var(--bg-panel); border: 1px solid var(--border); color: var(--text-main); padding: 11px 13px; border-radius: 12px; font-size: 13px; font-weight: 600; cursor: pointer; transition: 0.2s; }
  .topic-item:hover { border-color: var(--primary); }
  .topic-item.active { background: linear-gradient(135deg, rgba(37,99,235,0.25), rgba(14,165,233,0.15)); border-color: #38bdf8; color: #38bdf8; }
  .code-box { background: #050914; border: 1px solid #1e293b; border-radius: 12px; padding: 14px; font-family: 'Fira Code', Consolas, monospace; font-size: 13.5px; color: #38bdf8; overflow-x: auto; white-space: pre-wrap; margin: 10px 0; line-height: 1.55; }
  .bullet-list { padding-left: 20px; color: #cbd5e1; line-height: 1.7; font-size: 14px; margin: 8px 0; }
  .info-callout { background: rgba(59, 130, 246, 0.1); border-left: 3px solid #3b82f6; padding: 12px 14px; border-radius: 8px; margin: 10px 0; font-size: 14px; color: #e2e8f0; line-height: 1.6; }
  .warn-callout { background: rgba(245, 158, 11, 0.1); border-left: 3px solid #f59e0b; padding: 12px 14px; border-radius: 8px; margin: 10px 0; font-size: 13.5px; color: #fde68a; line-height: 1.6; }

  .btn { border: none; border-radius: 11px; padding: 10px 16px; font-size: 13.5px; font-weight: 600; cursor: pointer; transition: 0.2s; display: inline-flex; align-items: center; justify-content: center; gap: 7px; }
  .btn-success { background: linear-gradient(135deg, #10b981, #059669); color: #fff; }
  .btn-success:hover { filter: brightness(1.08); transform: translateY(-1px); }
  .btn-primary { background: linear-gradient(135deg, #3b82f6, #2563eb); color: #fff; }
  .btn-primary:hover { filter: brightness(1.08); transform: translateY(-1px); }
  .btn-warning { background: linear-gradient(135deg, #f59e0b, #d97706); color: #fff; }
  .btn-warning:hover { filter: brightness(1.08); transform: translateY(-1px); }
  .btn-secondary { background: var(--bg-panel); color: var(--text-main); border: 1px solid var(--border); }
  .btn-secondary:hover { border-color: var(--primary); }
  .btn-danger { background: rgba(239,68,68,0.15); color: #f87171; border: 1px solid rgba(239,68,68,0.35); }
  .btn-danger:hover { background: rgba(239,68,68,0.28); }

  .error-banner { background: rgba(239, 68, 68, 0.14); border: 1.5px solid #ef4444; color: #fca5a5; padding: 14px 16px; border-radius: 12px; margin-top: 14px; font-size: 13.5px; line-height: 1.5; }
  .success-banner { background: rgba(16, 185, 129, 0.12); border: 1px solid rgba(16, 185, 129, 0.4); color: #6ee7b7; padding: 10px 14px; border-radius: 10px; margin-top: 14px; font-size: 13px; }

  .table-wrap { overflow-x: auto; margin-top: 12px; border: 1px solid var(--border); border-radius: 12px; }
  table.res-table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
  table.res-table th { background: #131f3d; color: #38bdf8; text-align: left; padding: 11px 14px; border-bottom: 1px solid var(--border); font-weight: 600; }
  table.res-table td { padding: 10px 14px; border-bottom: 1px solid rgba(30,45,82,0.6); color: #e2e8f0; }
  table.res-table tr:hover td { background: rgba(59,130,246,0.06); }

  .rank-pill { display: inline-flex; align-items: center; gap: 6px; padding: 5px 12px; border-radius: 999px; font-weight: 800; font-size: 13px; letter-spacing: 0.2px; }
  .rank-gold { background: linear-gradient(135deg, rgba(250, 204, 21, 0.24), rgba(234, 179, 8, 0.12)); border: 1.5px solid #facc15; color: #fde047; }
  .rank-silver { background: linear-gradient(135deg, rgba(226, 232, 240, 0.22), rgba(148, 163, 184, 0.12)); border: 1.5px solid #cbd5e1; color: #f1f5f9; }
  .rank-bronze { background: linear-gradient(135deg, rgba(251, 146, 60, 0.22), rgba(194, 65, 12, 0.12)); border: 1.5px solid #fb923c; color: #fdba74; }
  .rank-other { background: rgba(56, 189, 248, 0.12); border: 1px solid rgba(56, 189, 248, 0.35); color: #7dd3fc; }

  .input-field, .select-field { background: var(--bg-input); border: 1px solid var(--border); color: var(--text-main); padding: 10px 12px; border-radius: 10px; font-size: 13.5px; outline: none; width: 100%; }
  .input-field:focus, .select-field:focus { border-color: var(--primary); }

  .config-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }
  .topics-checkbox-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 10px; margin-top: 10px; }
  .topic-chk { display: flex; align-items: center; gap: 9px; background: var(--bg-panel); border: 1px solid var(--border); padding: 10px 12px; border-radius: 11px; cursor: pointer; font-size: 13px; transition: 0.2s; }
  .topic-chk:hover { border-color: var(--primary); }
  .topic-chk input { width: 16px; height: 16px; accent-color: var(--primary); }

  .timer-pill { background: rgba(245, 158, 11, 0.14); border: 1.5px solid #f59e0b; color: #fbbf24; font-weight: 800; font-size: 18px; padding: 8px 16px; border-radius: 12px; font-variant-numeric: tabular-nums; }
  .timer-pill.danger { background: rgba(239, 68, 68, 0.2); border-color: #ef4444; color: #f87171; animation: pulse 0.8s infinite; }
  @keyframes pulse { 50% { opacity: 0.6; } }

  .question-box { background: linear-gradient(145deg, #0f1a36, #0a1124); border: 1px solid #263966; border-radius: 16px; padding: 22px; margin: 16px 0; }
  .q-topic-tag { display: inline-block; background: rgba(56, 189, 248, 0.14); color: #38bdf8; font-size: 12px; font-weight: 700; padding: 4px 10px; border-radius: 8px; margin-bottom: 10px; }
  .q-text { font-size: 18px; font-weight: 700; line-height: 1.5; color: #fff; }

  .options-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 16px; }
  .opt-btn { text-align: left; background: var(--bg-panel); border: 1.5px solid var(--border); color: var(--text-main); padding: 15px 18px; border-radius: 13px; font-size: 14.5px; font-weight: 600; cursor: pointer; transition: 0.2s; }
  .opt-btn:hover { border-color: #38bdf8; background: #182649; transform: translateY(-1px); }
  .opt-btn.correct { background: rgba(16, 185, 129, 0.2) !important; border-color: #10b981 !important; color: #6ee7b7 !important; }
  .opt-btn.wrong { background: rgba(239, 68, 68, 0.2) !important; border-color: #ef4444 !important; color: #fca5a5 !important; }
  .opt-btn.selected-ans { background: rgba(59, 130, 246, 0.25) !important; border-color: #3b82f6 !important; color: #93c5fd !important; }

  .blocks-pool { display: flex; flex-wrap: wrap; gap: 10px; margin: 14px 0; }
  .sql-chip { background: linear-gradient(135deg, #1e293b, #0f172a); border: 1.5px solid #38bdf8; color: #e0f2fe; padding: 11px 16px; border-radius: 11px; font-size: 14px; font-weight: 600; cursor: pointer; transition: 0.15s; user-select: none; }
  .sql-chip:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(56,189,248,0.25); }
  .sql-chip.selected { background: #2563eb; border-color: #60a5fa; color: #fff; }

  .typing-sentence-box { background: #050914; border: 1.5px solid #1e3a8a; border-radius: 14px; padding: 18px; font-size: 16px; line-height: 2.2; color: #e2e8f0; margin: 12px 0; }
  .blank-keyboard-input { display: inline-block; width: 155px; background: #0f172a; border: 2px solid #38bdf8; color: #fde047; font-size: 15px; font-weight: 700; padding: 4px 10px; border-radius: 8px; text-align: center; outline: none; margin: 0 4px; text-transform: uppercase; }
  .blank-keyboard-input:focus { border-color: #10b981; box-shadow: 0 0 0 3px rgba(16,185,129,0.25); }

  .match-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 12px; }
  .match-col { display: flex; flex-direction: column; gap: 10px; }
  .match-item { background: var(--bg-panel); border: 1.5px solid var(--border); padding: 13px 15px; border-radius: 12px; cursor: pointer; font-size: 14px; font-weight: 600; transition: 0.2s; }
  .match-item:hover { border-color: #38bdf8; }
  .match-item.active-pick { border-color: #fbbf24; background: rgba(245, 158, 11, 0.18); color: #fde047; }
  .match-item.matched-ok { border-color: #10b981; background: rgba(16, 185, 129, 0.16); color: #6ee7b7; cursor: default; }
  .match-item.matched-err { border-color: #ef4444; background: rgba(239, 68, 68, 0.2); }

  .q-nav-pills { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; }
  .q-nav-dot { width: 34px; height: 34px; border-radius: 9px; border: 1px solid var(--border); background: var(--bg-panel); color: #cbd5e1; font-weight: 700; font-size: 13px; cursor: pointer; }
  .q-nav-dot.current { border-color: #38bdf8; background: #2563eb; color: #fff; }
  .q-nav-dot.answered { border-color: #10b981; background: rgba(16,185,129,0.2); color: #6ee7b7; }

  .games-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 16px; }
  .game-card { background: linear-gradient(160deg, #101b36, #0b1224); border: 1px solid var(--border); border-radius: 16px; padding: 20px; transition: 0.25s; display: flex; flex-direction: column; justify-content: space-between; }
  .game-card:hover { border-color: #38bdf8; transform: translateY(-3px); box-shadow: 0 12px 28px rgba(0,0,0,0.4); }
  .game-icon { font-size: 30px; margin-bottom: 10px; }

  .live-badge { display: inline-flex; align-items: center; gap: 6px; background: rgba(16,185,129,0.18); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.45); padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
  .live-dot { width: 8px; height: 8px; border-radius: 50%; background: #10b981; animation: pulse 1s infinite; }

  .qr-box { background: #fff; padding: 10px; border-radius: 14px; display: inline-flex; flex-direction: column; align-items: center; justify-content: center; box-shadow: 0 8px 25px rgba(0,0,0,0.4); }
  .qr-box img { width: 156px; height: 156px; display: block; }

  .modal-backdrop { position: fixed; inset: 0; background: rgba(2, 6, 23, 0.82); backdrop-filter: blur(6px); display: none; align-items: center; justify-content: center; z-index: 999; padding: 16px; }
  .modal-backdrop.open { display: flex; }
  .modal-box { background: var(--bg-card); border: 1px solid #2e4375; border-radius: 20px; max-width: 780px; width: 100%; max-height: 90vh; overflow-y: auto; padding: 24px; box-shadow: 0 25px 60px rgba(0,0,0,0.65); }

  @media (max-width: 960px) {
    .split-layout { grid-template-columns: 1fr; }
    .topic-menu { max-height: 240px; }
  }
  @media (max-width: 640px) {
    .config-grid, .options-grid, .match-grid { grid-template-columns: 1fr; }
    .topbar { padding: 12px; }
    .nav-btn { padding: 8px 11px; font-size: 12px; }
    .q-text { font-size: 16px; }
  }
</style>
</head>
<body>
<div class="container">
  <header class="topbar">
    <div class="brand">
      <div class="logo-badge">NET</div>
      <div>
        <h1>NetMaster Studio</h1>
        <span>Kompyuter Tarmoqlari: O'quv, Vositalar va Jonli Musobaqa Platformasi</span>
      </div>
    </div>
    <nav class="nav-tabs">
      <button class="nav-btn active" onclick="switchTab('darslar', this)">📚 Darslar (0 dan Pro gacha)</button>
      <button class="nav-btn" onclick="switchTab('qollanma', this)">📖 To'liq Qo'llanma</button>
      <button class="nav-btn" onclick="switchTab('vositalar', this)">🧮 IP & Subnet Kalkulyator</button>
      <button class="nav-btn" onclick="switchTab('testlar', this)">📝 Testlar</button>
      <button class="nav-btn" onclick="switchTab('oyinlar', this)">🎮 O'yinlar</button>
      <button class="nav-btn" onclick="switchTab('jonli', this)">🌐 Jonli Xona</button>
      <button class="nav-btn" onclick="switchTab('qoshish', this)">🔐 Kirish</button>
    </nav>
  </header>

  <!-- DARSLAR (0 DAN PRO GACHA) -->
  <section id="sec-darslar" class="section active">
    <div class="split-layout">
      <div class="card">
        <div class="card-title">📚 Kompyuter Tarmoqlari Darslari</div>
        <div class="card-sub">12 ta asosiy mavzu — bosqichma-bosqich tushuntirish</div>
        <div class="topic-menu" id="darslarMenu"></div>
      </div>
      <div class="card" id="darslarContent"></div>
    </div>
  </section>

  <!-- TO'LIQ QO'LLANMA -->
  <section id="sec-qollanma" class="section">
    <div class="split-layout">
      <div class="card">
        <div class="card-title">📖 To'liq Qo'llanma</div>
        <div class="card-sub">OSI, Portlar, CIDR, CLI buyruqlar va IEEE standartlari</div>
        <div class="topic-menu" id="qollanmaMenu"></div>
      </div>
      <div class="card" id="qollanmaContent"></div>
    </div>
  </section>

  <!-- IP & SUBNET KALKULYATOR -->
  <section id="sec-vositalar" class="section">
    <div class="card" style="max-width:860px; margin:0 auto;">
      <div class="card-title">🧮 IPv4 & CIDR Subnetting Kalkulyatori</div>
      <div class="card-sub">Istalgan IP-manzil va prefiksni kiriting (masalan: <code>192.168.10.68/26</code> yoki <code>10.0.5.14/30</code>)</div>
      <div style="display:flex; gap:10px; flex-wrap:wrap; margin-bottom:14px;">
        <input type="text" id="subnetInput" class="input-field" style="flex:1; font-family:monospace; font-size:16px;" value="192.168.10.68/26" placeholder="Masalan: 192.168.1.45/26">
        <button class="btn btn-success" onclick="calculateSubnet()">⚡ Hisoblash</button>
      </div>
      <div id="subnetResultArea"></div>
    </div>
  </section>

  <!-- TESTLAR -->
  <section id="sec-testlar" class="section">
    <div id="testSetupCard" class="card">
      <div class="card-title">📝 Tarmoq Bilimlarini Tekshirish Testi</div>
      <div class="card-sub">Mavzular, savollar soni va vaqt rejimini tanlang</div>
      <div class="config-grid">
        <div>
          <label style="font-size:13px; color:var(--text-muted); display:block; margin-bottom:6px;">Savollar soni (1 dan 100 gacha):</label>
          <input type="number" id="testCount" class="input-field" min="1" max="100" value="15">
        </div>
        <div>
          <label style="font-size:13px; color:var(--text-muted); display:block; margin-bottom:6px;">Vaqt rejimi:</label>
          <select id="testTimePreset" class="select-field">
            <option value="per_q:30" selected>Har 1 ta savol uchun — 30 soniya</option>
            <option value="per_q:15">Har 1 ta savol uchun — 15 soniya</option>
            <option value="per_q:60">Har 1 ta savol uchun — 60 soniya</option>
            <option value="total:300">Umumiy vaqt — 5 daqiqa (barcha savollar uchun)</option>
            <option value="total:600">Umumiy vaqt — 10 daqiqa (barcha savollar uchun)</option>
            <option value="total:900">Umumiy vaqt — 15 daqiqa (barcha savollar uchun)</option>
          </select>
        </div>
      </div>
      <div style="display:flex; justify-content:space-between; align-items:center; margin-top:10px;">
        <span style="font-size:13.5px; font-weight:600;">Mavzularni tanlang:</span>
        <div style="display:flex; gap:8px;">
          <button class="btn btn-secondary" style="padding:6px 10px; font-size:12px;" onclick="toggleAllCheckboxes('testTopicChk', true)">Barchasi</button>
          <button class="btn btn-secondary" style="padding:6px 10px; font-size:12px;" onclick="toggleAllCheckboxes('testTopicChk', false)">Tozalash</button>
        </div>
      </div>
      <div class="topics-checkbox-grid" id="testTopicsGrid"></div>
      <button class="btn btn-primary" style="width:100%; margin-top:18px; padding:14px; font-size:15px;" onclick="startBlockTest()">🚀 Testni Boshlash</button>
    </div>

    <div id="testActiveCard" class="card" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
        <div>
          <span id="testProgressText" style="font-weight:700; color:#38bdf8; font-size:15px;">Savol</span>
          <div style="height:6px; width:220px; background:#1e293b; border-radius:6px; margin-top:6px; overflow:hidden;">
            <div id="testProgressBar" style="height:100%; width:10%; background:#3b82f6; transition:0.3s;"></div>
          </div>
        </div>
        <div style="display:flex; align-items:center; gap:12px;">
          <div id="testTimer" class="timer-pill">00:30</div>
          <button class="btn btn-danger" onclick="finishBlockTest()">Yakunlash</button>
        </div>
      </div>

      <div id="testTotalNav" class="q-nav-pills" style="display:none;"></div>

      <div class="question-box">
        <div id="testQTopic" class="q-topic-tag">Mavzu</div>
        <div id="testQText" class="q-text">Savol</div>
        <div id="testOptions" class="options-grid"></div>
        <div id="testFeedback" style="margin-top:14px;"></div>
        <div id="testNextPerQWrap" style="display:none; margin-top:14px;">
          <button class="btn btn-primary" onclick="nextPerQTestQuestion()">Keyingi savol →</button>
        </div>
        <div id="testTotalControls" style="display:none; justify-content:space-between; margin-top:16px;">
          <button class="btn btn-secondary" onclick="navigateTotalTest(-1)">← Oldingi</button>
          <button class="btn btn-primary" onclick="navigateTotalTest(1)">Keyingi →</button>
        </div>
      </div>
    </div>

    <div id="testResultCard" class="card" style="display:none; text-align:center;">
      <h2 style="font-size:24px; margin-bottom:10px;">📊 Test Yakunlandi!</h2>
      <p id="testSummaryText" style="font-size:16px; color:#cbd5e1; margin-bottom:20px;"></p>
      <button class="btn btn-primary" onclick="resetBlockTest()">🔄 Yangi Test Tuzish</button>
    </div>
  </section>

  <!-- O'YINLAR -->
  <section id="sec-oyinlar" class="section">
    <div id="gamesHub">
      <div class="card" style="margin-bottom:18px;">
        <div class="card-title">🎮 Interaktiv Kompyuter Tarmoqlari O'yinlari</div>
        <div class="card-sub">O'zingiz yoqtirgan o'yin turini tanlab yakka tartibda mashq qiling. Jamoaviy musobaqa uchun yuqoridagi <b>"🌐 Jonli Xona"</b> bo'limiga o'ting.</div>
        <div class="games-grid" id="gamesCardsGrid"></div>
      </div>
    </div>
  </section>

  <!-- JONLI XONA -->
  <section id="sec-jonli" class="section">
    <div id="jonliTopPanels" class="split-layout" style="grid-template-columns: 1fr 1.25fr; margin-bottom: 18px;">
      <div class="card">
        <div class="card-title">🚪 Xonaga Qo'shilish</div>
        <div class="card-sub">Xona kodini kiriting yoki QR-kodni telefon kamerasi bilan skaner qiling</div>
        <div style="display:flex; flex-direction:column; gap:11px;">
          <input type="text" id="roomPlayerName" class="input-field" placeholder="Ism-familiyangiz...">
          <input type="text" id="joinRoomCodeInput" class="input-field" style="text-transform:uppercase; font-weight:700; letter-spacing:2px;" placeholder="XONA KODI (masalan: A7K9P2)">
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <button class="btn btn-success" style="flex:1;" onclick="joinExistingRoom()">🚀 Xonaga Kirish</button>
            <button class="btn btn-secondary" onclick="openQrScannerModal()">📷 QR Skaner</button>
          </div>
          <button class="btn btn-secondary" onclick="openHistoryModal()">📜 Oldingi Xonalar Statistikasi</button>
        </div>
      </div>

      <div class="card">
        <div class="card-title">🌐 Yangi Jonli Xona Ochish</div>
        <div class="card-sub">O'yin yoki test turini tanlab xona oching, QR-kod va kodni talabalarga ulashing</div>
        <div class="config-grid" style="margin-bottom:10px;">
          <div>
            <label style="font-size:12.5px; color:var(--text-muted); display:block; margin-bottom:5px;">O'yin / Test turi:</label>
            <select id="liveRoomModeSelect" class="select-field"></select>
          </div>
          <div>
            <label style="font-size:12.5px; color:var(--text-muted); display:block; margin-bottom:5px;">Vaqt rejimi:</label>
            <select id="liveRoomTimePreset" class="select-field">
              <option value="per_q:30" selected>Har 1 ta savol — 30 soniya</option>
              <option value="per_q:15">Har 1 ta savol — 15 soniya</option>
              <option value="per_q:60">Har 1 ta savol — 60 soniya</option>
              <option value="total:300">Umumiy vaqt — 5 daqiqa</option>
              <option value="total:600">Umumiy vaqt — 10 daqiqa</option>
              <option value="total:900">Umumiy vaqt — 15 daqiqa</option>
            </select>
          </div>
        </div>
        <div style="display:grid; grid-template-columns: 140px 1fr; gap:10px; align-items:end; margin-bottom:12px;">
          <div>
            <label style="font-size:12.5px; color:var(--text-muted); display:block; margin-bottom:5px;">Savollar soni:</label>
            <input type="number" id="liveRoomCount" class="input-field" min="1" max="100" value="10">
          </div>
          <div style="display:flex; gap:8px; justify-content:flex-end;">
            <button class="btn btn-secondary" style="font-size:12px;" onclick="toggleAllCheckboxes('liveTopicChk', true)">Barcha mavzular</button>
            <button class="btn btn-secondary" style="font-size:12px;" onclick="toggleAllCheckboxes('liveTopicChk', false)">Tozalash</button>
          </div>
        </div>
        <div class="topics-checkbox-grid" id="liveTopicsGrid" style="max-height:145px; overflow-y:auto; margin-bottom:14px;"></div>
        <button class="btn btn-primary" style="width:100%; padding:13px;" onclick="createLiveRoomDirectly()">✨ Jonli Xona Yaratish (Kod & QR)</button>
      </div>
    </div>

    <div id="mainRoomMonitor" class="card" style="display:none; margin-bottom:18px; border-color:#2563eb;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:18px; margin-bottom:16px;">
        <div style="display:flex; align-items:center; gap:18px; flex-wrap:wrap;">
          <div class="qr-box">
            <img id="roomQrImg" src="" alt="QR Kod">
            <span style="color:#0f172a; font-size:11px; font-weight:700; margin-top:4px;">Skaner qiling</span>
          </div>
          <div>
            <span style="font-size:12.5px; color:#94a3b8;">Xona kodi:</span>
            <div style="display:flex; align-items:center; gap:10px; margin-top:2px;">
              <span id="mainRoomCodeText" style="font-size:32px; font-weight:900; color:#fbbf24; letter-spacing:3px;">------</span>
              <button class="btn btn-secondary" style="padding:6px 11px; font-size:12px;" onclick="copyRoomLink()">📋 Havolani Nusxalash</button>
            </div>
            <div style="margin-top:6px;">
              <span id="mainRoomStatusBadge" class="live-badge"><span class="live-dot"></span> KUTILMOQDA</span>
            </div>
            <div id="mainRoomMetaText" style="font-size:13px; color:#cbd5e1; margin-top:6px;"></div>
          </div>
        </div>

        <div style="display:flex; gap:10px; flex-wrap:wrap;">
          <button id="startMainRoomBtn" class="btn btn-success" style="padding:13px 20px; font-size:15px;" onclick="startMainRoom()">▶ Boshlash</button>
          <button class="btn btn-danger" onclick="closeMainRoom()">⛔ Xonani Yakunlash</button>
        </div>
      </div>

      <div id="mainRoomStatsTable"></div>
    </div>

    <div id="waitingLobbyCard" class="card" style="display:none; text-align:center; padding:34px 20px; margin-bottom:18px; border-color:#3b82f6;">
      <div style="font-size:42px; margin-bottom:10px;">⏳</div>
      <h2 style="font-size:22px; color:#38bdf8; margin-bottom:8px;">Xonaga muvaffaqiyatli qo'shildingiz!</h2>
      <p style="color:#cbd5e1; font-size:15px; margin-bottom:14px;">
        Admin <b>"▶ Boshlash"</b> tugmasini bosishi kutilmoqda. Boshlangan zahoti savollar avtomatik ochiladi.
      </p>
      <div id="lobbyPlayersList" style="max-width:540px; margin:0 auto 18px; color:#fde047; font-weight:600;"></div>
      <button class="btn btn-secondary" onclick="leaveWaitingLobby()">← Xonadan Chiqish</button>
    </div>
  </section>

  <!-- UMUMIY O'YIN ARENASI -->
  <div id="activeGameArena" class="card" style="display:none; margin-top:10px;">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
      <button class="btn btn-secondary" onclick="exitGame()">← Chiqish</button>
      <div style="text-align:center;">
        <h3 id="gameActiveTitle" style="font-size:18px; color:#38bdf8;">O'yin</h3>
        <span id="gameActiveProgress" style="font-size:13px; color:#fbbf24;"></span>
      </div>
      <div id="gameTimer" class="timer-pill">00:30</div>
    </div>

    <div id="gameTotalNav" class="q-nav-pills" style="display:none;"></div>

    <div class="question-box">
      <div id="gameQTopic" class="q-topic-tag">Mavzu</div>
      <div id="gameQText" class="q-text">Topshiriq</div>
      <div id="gameDynamicBody" style="margin-top:16px;"></div>
      <div id="gameFeedback" style="margin-top:14px;"></div>
      <div id="gameNextPerQWrap" style="display:none; margin-top:14px;">
        <button class="btn btn-primary" onclick="nextPerQGameStep()">Keyingi topshiriq →</button>
      </div>
      <div id="gameTotalControls" style="display:none; justify-content:space-between; margin-top:16px;">
        <button class="btn btn-secondary" onclick="navigateTotalGame(-1)">← Oldingi</button>
        <button class="btn btn-success" onclick="finishTotalGameEarly()">✅ Barchasini Yakunlash</button>
        <button class="btn btn-primary" onclick="navigateTotalGame(1)">Keyingi →</button>
      </div>
    </div>
  </div>

  <!-- KIRISH -->
  <section id="sec-qoshish" class="section">
    <div id="teacherLoginCard" class="card" style="max-width:440px; margin:20px auto;">
      <div class="card-title">🔐 Tizimga Kirish</div>
      <div class="card-sub">Bazaga yangi savollar qo'shish uchun login va parolni kiriting</div>
      <div style="display:flex; flex-direction:column; gap:12px;">
        <input type="text" id="teacherLoginInput" class="input-field" placeholder="Login">
        <input type="password" id="teacherPassInput" class="input-field" placeholder="Parol">
        <button class="btn btn-primary" onclick="teacherLogin()">🔓 Kirish</button>
        <div id="teacherLoginMsg"></div>
      </div>
    </div>

    <div id="teacherDashboard" style="display:none; max-width:920px; margin:0 auto;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:16px;">
        <h2 style="font-size:19px; color:#38bdf8;">➕ Bazaga Savol Qo'shish</h2>
        <button class="btn btn-danger" onclick="teacherLogout()">🚪 Chiqish</button>
      </div>

      <div class="split-layout" style="grid-template-columns: 1.35fr 1fr;">
        <div class="card">
          <div class="card-title">📝 Yangi Savol Kiritish</div>
          <div class="card-sub">Qo'shilgan savol darhol test va o'yinlar bazasiga tushadi</div>
          <div style="display:flex; flex-direction:column; gap:11px;">
            <select id="addTopic" class="select-field"></select>
            <input type="text" id="addQText" class="input-field" placeholder="Savol matnini kiriting...">
            <input type="text" id="addOptA" class="input-field" placeholder="A variant">
            <input type="text" id="addOptB" class="input-field" placeholder="B variant">
            <input type="text" id="addOptC" class="input-field" placeholder="C variant">
            <input type="text" id="addOptD" class="input-field" placeholder="D variant">
            <select id="addCorrect" class="select-field">
              <option value="0">To'g'ri javob: A variant</option>
              <option value="1">To'g'ri javob: B variant</option>
              <option value="2">To'g'ri javob: C variant</option>
              <option value="3">To'g'ri javob: D variant</option>
            </select>
            <button class="btn btn-success" onclick="submitNewQuestion()">💾 Savolni Saqlash</button>
            <div id="addQMsg"></div>
          </div>
        </div>

        <div class="card">
          <div class="card-title">🔑 Login va Parolni O'zgartirish</div>
          <div class="card-sub">Yangi login va parol bazada doimiy saqlanadi</div>
          <div style="display:flex; flex-direction:column; gap:11px;">
            <input type="text" id="newAdminLogin" class="input-field" placeholder="Yangi login">
            <input type="password" id="newAdminPass" class="input-field" placeholder="Yangi parol">
            <button class="btn btn-warning" onclick="changeAdminCredentials()">🔄 Yangilash</button>
            <div id="credChangeMsg"></div>
          </div>
        </div>
      </div>
    </div>
  </section>
</div>

<!-- Yakka O'yin Sozlamalari Modali -->
<div id="gameSetupModal" class="modal-backdrop">
  <div class="modal-box">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
      <h2 id="modalGameTitle" style="font-size:20px; color:#38bdf8;">⚙️ Yakka Mashq Sozlamalari</h2>
      <button class="btn btn-secondary" style="padding:6px 12px;" onclick="closeGameSetup()">✕</button>
    </div>
    <div class="config-grid">
      <div>
        <label style="font-size:13px; color:var(--text-muted); display:block; margin-bottom:6px;">Savollar soni (1 dan 100 gacha):</label>
        <input type="number" id="gameCountInput" class="input-field" min="1" max="100" value="10">
      </div>
      <div>
        <label style="font-size:13px; color:var(--text-muted); display:block; margin-bottom:6px;">Vaqt rejimi:</label>
        <select id="gameTimePreset" class="select-field">
          <option value="per_q:30" selected>Har 1 ta savol uchun — 30 soniya</option>
          <option value="per_q:15">Har 1 ta savol uchun — 15 soniya</option>
          <option value="per_q:60">Har 1 ta savol uchun — 60 soniya</option>
          <option value="total:300">Umumiy vaqt — 5 daqiqa</option>
          <option value="total:600">Umumiy vaqt — 10 daqiqa</option>
          <option value="total:900">Umumiy vaqt — 15 daqiqa</option>
        </select>
      </div>
    </div>
    <div style="display:flex; justify-content:space-between; align-items:center; margin-top:10px;">
      <span style="font-size:13.5px; font-weight:600;">Mavzularni tanlang:</span>
      <div style="display:flex; gap:8px;">
        <button class="btn btn-secondary" style="padding:5px 10px; font-size:12px;" onclick="toggleAllCheckboxes('gameTopicChk', true)">Barchasi</button>
        <button class="btn btn-secondary" style="padding:5px 10px; font-size:12px;" onclick="toggleAllCheckboxes('gameTopicChk', false)">Tozalash</button>
      </div>
    </div>
    <div class="topics-checkbox-grid" id="gameTopicsGrid"></div>
    <div style="display:flex; gap:10px; flex-wrap:wrap; justify-content:flex-end; margin-top:20px;">
      <button class="btn btn-secondary" onclick="closeGameSetup()">Bekor qilish</button>
      <button class="btn btn-primary" onclick="launchSoloGame()">▶ Boshlash</button>
    </div>
  </div>
</div>

<!-- QR Skaner Modali -->
<div id="qrScannerModal" class="modal-backdrop">
  <div class="modal-box" style="max-width:480px; text-align:center;">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
      <h3 style="font-size:18px; color:#38bdf8;">📷 QR Kodni Skaner Qiling</h3>
      <button class="btn btn-secondary" style="padding:5px 11px;" onclick="closeQrScannerModal()">✕</button>
    </div>
    <p style="font-size:13px; color:#cbd5e1; margin-bottom:12px;">Kamerani xona QR-kodiga qarating yoki telefon kamerasi orqali skaner qiling.</p>
    <video id="qrVideo" autoplay playsinline style="width:100%; border-radius:14px; background:#000; border:1px solid var(--border);"></video>
    <div id="qrScanStatus" style="margin-top:10px; font-size:13px; color:#fbbf24;">Kamera ishga tushirilmoqda...</div>
  </div>
</div>

<!-- Batafsil tahlil modali -->
<div id="playerDetailModal" class="modal-backdrop">
  <div class="modal-box">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
      <h3 id="detailModalTitle" style="font-size:18px; color:#38bdf8;">Natijalar tahlili</h3>
      <button class="btn btn-secondary" style="padding:5px 11px;" onclick="document.getElementById('playerDetailModal').classList.remove('open')">✕</button>
    </div>
    <div id="detailModalBody"></div>
  </div>
</div>

<!-- Saqlangan statistikalar modali -->
<div id="historyModal" class="modal-backdrop">
  <div class="modal-box">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
      <h3 style="font-size:18px; color:#38bdf8;">📜 Saqlangan Xonalar va Statistikalar</h3>
      <button class="btn btn-secondary" style="padding:5px 11px;" onclick="document.getElementById('historyModal').classList.remove('open')">✕</button>
    </div>
    <div id="historyModalBody"></div>
  </div>
</div>

<script>
const TOPICS = {{ topics | tojson }};
const LESSONS = {{ lessons | tojson }};
const REF_GUIDE = {{ ref_guide | tojson }};
const GAME_MODES = {{ game_modes | tojson }};

function formatRankBadge(rank) {
  if (rank === 1) return `<span class="rank-pill rank-gold">🥇 1-o'rin</span>`;
  if (rank === 2) return `<span class="rank-pill rank-silver">🥈 2-o'rin</span>`;
  if (rank === 3) return `<span class="rank-pill rank-bronze">🥉 3-o'rin</span>`;
  return `<span class="rank-pill rank-other">⭐ ${rank}-o'rin</span>`;
}

function formatDuration(sec) {
  const s = Math.max(0, parseInt(sec) || 0);
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${String(m).padStart(2, '0')}:${String(rem).padStart(2, '0')}`;
}

function stripQuestionNumber(qText) {
  let t = (qText || '').trim();
  while (true) {
    const nt = t.replace(/^(?:savol\s*)?(?:\[\s*#?\d+\s*\]|\(\s*#?\d+\s*\)|#?\d+)\s*[\.\)\:\-\]]*\s*/i, '').trim();
    if (nt === t) break;
    t = nt;
  }
  return t;
}

function switchTab(tabId, btn) {
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('sec-' + tabId).classList.add('active');
  if (btn) btn.classList.add('active');
  if (tabId === 'qoshish') checkTeacherAuth();
  if (tabId === 'vositalar') calculateSubnet();
}

function initMenus() {
  const dMenu = document.getElementById('darslarMenu');
  const qMenu = document.getElementById('qollanmaMenu');
  const testGrid = document.getElementById('testTopicsGrid');
  const gameGrid = document.getElementById('gameTopicsGrid');
  const liveGrid = document.getElementById('liveTopicsGrid');
  const addSel = document.getElementById('addTopic');
  const gamesCardsGrid = document.getElementById('gamesCardsGrid');
  const liveModeSel = document.getElementById('liveRoomModeSelect');

  GAME_MODES.forEach((gm) => {
    liveModeSel.innerHTML += `<option value="${gm.id}">${gm.icon} ${gm.title}</option>`;
    if (gm.id !== 'classic_test') {
      gamesCardsGrid.innerHTML += `
        <div class="game-card">
          <div>
            <div class="game-icon">${gm.icon}</div>
            <div class="card-title">${gm.title}</div>
            <div class="card-sub">${gm.desc}</div>
          </div>
          <button class="btn btn-primary" onclick="openGameSetup('${gm.id}')">▶ O'yinni Boshlash</button>
        </div>
      `;
    }
  });

  TOPICS.forEach((t, idx) => {
    const b1 = document.createElement('button');
    b1.className = 'topic-item' + (idx === 0 ? ' active' : '');
    b1.textContent = t;
    b1.onclick = () => {
      document.querySelectorAll('#darslarMenu .topic-item').forEach(el => el.classList.remove('active'));
      b1.classList.add('active');
      renderZeroToProLesson(t);
    };
    dMenu.appendChild(b1);

    testGrid.innerHTML += `<label class="topic-chk"><input type="checkbox" class="testTopicChk" value="${t}" checked><span>${t}</span></label>`;
    gameGrid.innerHTML += `<label class="topic-chk"><input type="checkbox" class="gameTopicChk" value="${t}" checked><span>${t}</span></label>`;
    liveGrid.innerHTML += `<label class="topic-chk"><input type="checkbox" class="liveTopicChk" value="${t}" checked><span>${t}</span></label>`;
    addSel.innerHTML += `<option value="${t}">${t}</option>`;
  });

  const refKeys = Object.keys(REF_GUIDE);
  refKeys.forEach((rk, idx) => {
    const b2 = document.createElement('button');
    b2.className = 'topic-item' + (idx === 0 ? ' active' : '');
    b2.textContent = rk;
    b2.onclick = () => {
      document.querySelectorAll('#qollanmaMenu .topic-item').forEach(el => el.classList.remove('active'));
      b2.classList.add('active');
      renderReferenceSection(rk);
    };
    qMenu.appendChild(b2);
  });

  renderZeroToProLesson(TOPICS[0]);
  renderReferenceSection(refKeys[0]);
}

function renderZeroToProLesson(topic) {
  const data = LESSONS[topic];
  if (!data) return;
  const stepsHtml = data.steps.map(s => `<li>${s}</li>`).join('');
  const mistakesHtml = data.mistakes.map(m => `<li>${m}</li>`).join('');
  document.getElementById('darslarContent').innerHTML = `
    <div class="q-topic-tag">Kompyuter Tarmoqlari • Amaliy Dars</div>
    <h2 style="font-size:22px; margin-bottom:10px; color:#fff;">${data.title}</h2>
    <div class="info-callout"><strong>🎯 Nima uchun kerak?</strong><br>${data.why}</div>
    <p style="color:#cbd5e1; line-height:1.7; font-size:14.5px; margin:12px 0;">${data.desc}</p>
    <h4 style="color:#38bdf8; margin-top:14px;">🪜 Qadam-baqadam tahlil:</h4>
    <ul class="bullet-list">${stepsHtml}</ul>
    <h4 style="color:#38bdf8; margin-top:14px;">📌 Asosiy Qoidalar va Standartlar:</h4>
    <div class="code-box">${data.syntax}</div>
    <div class="warn-callout"><strong>⚠️ Ko'p uchraydigan xatolar:</strong><ul class="bullet-list" style="margin-top:4px;">${mistakesHtml}</ul></div>
    <h4 style="color:#10b981; margin-top:14px;">✅ Amaliy Eslatma / Buyruq:</h4>
    <div class="code-box" style="color:#6ee7b7;">${data.example}</div>
  `;
}

function renderReferenceSection(key) {
  const item = REF_GUIDE[key];
  if (!item) return;
  const ths = item.table_headers.map(h => `<th>${h}</th>`).join('');
  const trs = item.table_rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('');
  document.getElementById('qollanmaContent').innerHTML = `
    <div class="q-topic-tag">${item.badge}</div>
    <h2 style="font-size:22px; margin-bottom:10px; color:#fff;">${item.title}</h2>
    <p style="color:#cbd5e1; line-height:1.65; font-size:14.5px; margin-bottom:14px;">${item.intro}</p>
    <div class="table-wrap">
      <table class="res-table">
        <thead><tr>${ths}</tr></thead>
        <tbody>${trs}</tbody>
      </table>
    </div>
    <h4 style="color:#38bdf8; margin-top:16px;">💻 Amaliy namuna:</h4>
    <div class="code-box">${item.code}</div>
  `;
}

/* ================= SUBNET KALKULYATOR ================= */
async function calculateSubnet() {
  const cidrInput = document.getElementById('subnetInput').value;
  const area = document.getElementById('subnetResultArea');
  const res = await fetch('/api/calc_subnet', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ cidr_input: cidrInput })
  });
  const d = await res.json();
  if (!d.ok) {
    area.innerHTML = `<div class="error-banner">${d.error}</div>`;
    return;
  }
  area.innerHTML = `
    <div class="table-wrap">
      <table class="res-table">
        <thead><tr><th>Tarmoq Parametri</th><th>O'nlik Qiymat</th><th>Ikkilik (Binary) Ko'rinish</th></tr></thead>
        <tbody>
          <tr><td><b>IP Manzil (${d.ip_class} sinf • ${d.ip_type})</b></td><td><code>${d.ip}/${d.prefix}</code></td><td><code>${d.ip_binary}</code></td></tr>
          <tr><td><b>Subnet Mask</b></td><td><code>${d.mask}</code></td><td><code>${d.mask_binary}</code></td></tr>
          <tr><td><b>Wildcard Mask</b></td><td><code>${d.wildcard}</code></td><td>—</td></tr>
          <tr><td><b>Network ID (Tarmoq manzili)</b></td><td style="color:#6ee7b7; font-weight:700;"><code>${d.network}</code></td><td>—</td></tr>
          <tr><td><b>Broadcast Manzil</b></td><td style="color:#fbbf24; font-weight:700;"><code>${d.broadcast}</code></td><td>—</td></tr>
          <tr><td><b>Foydali Xostlar Oralig'i</b></td><td><code>${d.first_host} — ${d.last_host}</code></td><td><b>${d.usable_hosts} ta xost</b></td></tr>
        </tbody>
      </table>
    </div>
  `;
}

function toggleAllCheckboxes(cls, state) {
  document.querySelectorAll('.' + cls).forEach(cb => cb.checked = state);
}

/* ================= TESTLAR (AVTO-O'TISH YO'Q) ================= */
let testQuestions = [];
let testIdx = 0;
let testCorrectCount = 0;
let testTimeMode = 'per_q';
let testTimeSec = 30;
let testRemaining = 30;
let testInterval = null;
let testLocked = false;
let testUserAnswers = {};

async function startBlockTest() {
  const topics = Array.from(document.querySelectorAll('.testTopicChk:checked')).map(c => c.value);
  let count = Math.max(1, Math.min(100, parseInt(document.getElementById('testCount').value) || 15));
  document.getElementById('testCount').value = count;

  const preset = document.getElementById('testTimePreset').value.split(':');
  testTimeMode = preset[0];
  testTimeSec = parseInt(preset[1]) || 30;

  const res = await fetch('/api/questions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ topics, count })
  });
  const data = await res.json();
  testQuestions = data.questions;
  testIdx = 0;
  testCorrectCount = 0;
  testUserAnswers = {};

  document.getElementById('testSetupCard').style.display = 'none';
  document.getElementById('testResultCard').style.display = 'none';
  document.getElementById('testActiveCard').style.display = 'block';

  clearInterval(testInterval);
  if (testTimeMode === 'total') {
    document.getElementById('testTotalNav').style.display = 'flex';
    document.getElementById('testTotalControls').style.display = 'flex';
    document.getElementById('testNextPerQWrap').style.display = 'none';
    testRemaining = testTimeSec;
    updateTimerDisplay('testTimer', testRemaining);
    testInterval = setInterval(() => {
      testRemaining--;
      updateTimerDisplay('testTimer', testRemaining);
      if (testRemaining <= 0) {
        clearInterval(testInterval);
        finishBlockTest();
      }
    }, 1000);
  } else {
    document.getElementById('testTotalNav').style.display = 'none';
    document.getElementById('testTotalControls').style.display = 'none';
  }
  renderTestQuestion();
}

function renderTestTotalNav() {
  const nav = document.getElementById('testTotalNav');
  nav.innerHTML = testQuestions.map((_, i) => {
    const isCurr = i === testIdx ? 'current' : '';
    const isAns = testUserAnswers[i] !== undefined ? 'answered' : '';
    return `<button class="q-nav-dot ${isCurr} ${isAns}" onclick="jumpToTotalTest(${i})">•</button>`;
  }).join('');
}

function jumpToTotalTest(i) {
  testIdx = i;
  renderTestQuestion();
}

function navigateTotalTest(delta) {
  const next = testIdx + delta;
  if (next >= 0 && next < testQuestions.length) {
    testIdx = next;
    renderTestQuestion();
  }
}

function nextPerQTestQuestion() {
  testIdx++;
  renderTestQuestion();
}

function renderTestQuestion() {
  if (testTimeMode === 'per_q') {
    clearInterval(testInterval);
  }
  if (testIdx >= testQuestions.length) {
    finishBlockTest();
    return;
  }
  testLocked = false;
  const q = testQuestions[testIdx];
  document.getElementById('testProgressText').textContent = `Jarayon`;
  document.getElementById('testProgressBar').style.width = `${((testIdx + 1) / testQuestions.length) * 100}%`;
  document.getElementById('testQTopic').textContent = q.topic;
  document.getElementById('testQText').textContent = stripQuestionNumber(q.question);
  document.getElementById('testFeedback').innerHTML = '';
  document.getElementById('testNextPerQWrap').style.display = 'none';

  const letters = ['A', 'B', 'C', 'D'];
  document.getElementById('testOptions').innerHTML = q.options.map((opt, i) => {
    const selClass = (testTimeMode === 'total' && testUserAnswers[testIdx] === i) ? 'selected-ans' : '';
    return `<button class="opt-btn ${selClass}" onclick="answerTestOption(${i}, this)"><b>${letters[i]})</b> ${opt}</button>`;
  }).join('');

  if (testTimeMode === 'total') {
    renderTestTotalNav();
  } else {
    testRemaining = testTimeSec;
    updateTimerDisplay('testTimer', testRemaining);
    testInterval = setInterval(() => {
      testRemaining--;
      updateTimerDisplay('testTimer', testRemaining);
      if (testRemaining <= 0) {
        clearInterval(testInterval);
        handleTestTimeout();
      }
    }, 1000);
  }
}

function answerTestOption(chosenIdx, btn) {
  if (testTimeMode === 'total') {
    testUserAnswers[testIdx] = chosenIdx;
    document.querySelectorAll('#testOptions .opt-btn').forEach(b => b.classList.remove('selected-ans'));
    btn.classList.add('selected-ans');
    renderTestTotalNav();
    return;
  }

  if (testLocked) return;
  testLocked = true;
  clearInterval(testInterval);
  const q = testQuestions[testIdx];
  const btns = document.querySelectorAll('#testOptions .opt-btn');
  btns[q.correct].classList.add('correct');

  if (chosenIdx === q.correct) {
    testCorrectCount++;
    document.getElementById('testFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri!</div>`;
  } else {
    btn.classList.add('wrong');
    document.getElementById('testFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'ri javob: <code>${q.options[q.correct]}</code></div>`;
  }
  document.getElementById('testNextPerQWrap').style.display = 'block';
}

function handleTestTimeout() {
  if (testLocked || testTimeMode === 'total') return;
  testLocked = true;
  const q = testQuestions[testIdx];
  const btns = document.querySelectorAll('#testOptions .opt-btn');
  if (btns[q.correct]) btns[q.correct].classList.add('correct');
  document.getElementById('testFeedback').innerHTML = `<div class="error-banner"><strong>⏰ Vaqt tugadi!</strong>To'g'ri javob: <code>${q.options[q.correct]}</code></div>`;
  document.getElementById('testNextPerQWrap').style.display = 'block';
}

function finishBlockTest() {
  clearInterval(testInterval);
  if (testTimeMode === 'total') {
    testCorrectCount = 0;
    testQuestions.forEach((q, idx) => {
      if (testUserAnswers[idx] === q.correct) testCorrectCount++;
    });
  }
  document.getElementById('testActiveCard').style.display = 'none';
  document.getElementById('testResultCard').style.display = 'block';
  const pct = testQuestions.length ? Math.round((testCorrectCount / testQuestions.length) * 100) : 0;
  document.getElementById('testSummaryText').innerHTML = `Jami <b>${testQuestions.length}</b> ta savoldan <b>${testCorrectCount}</b> tasiga to'g'ri javob berdingiz (<b>${pct}%</b>).`;
}

function resetBlockTest() {
  document.getElementById('testResultCard').style.display = 'none';
  document.getElementById('testSetupCard').style.display = 'block';
}

/* ================= REYTING JADVALI VA TARIX ================= */
let latestLeaderboardCache = [];

function renderLeaderboardHTML(data, roomCode) {
  latestLeaderboardCache = data.leaderboard || [];
  if (!latestLeaderboardCache.length) {
    return `<div style="color:#94a3b8; font-size:13px; padding:10px;">Ishtirokchilar <b>${roomCode}</b> kodi yoki QR-kod orqali qo'shilishi kutilmoqda...</div>`;
  }
  const rowsHtml = latestLeaderboardCache.map((p, idx) => `
    <tr>
      <td>${formatRankBadge(p.rank)}</td>
      <td><b>${p.player_name}</b></td>
      <td><b>${Math.min(p.current_q, data.total_questions)} / ${data.total_questions}</b></td>
      <td style="color:#6ee7b7; font-weight:700;">✅ ${p.correct_count}</td>
      <td style="color:#fca5a5; font-weight:700;">❌ ${p.wrong_count}</td>
      <td style="color:#fbbf24; font-weight:700;">⏱️ ${formatDuration(p.total_time_sec)}</td>
      <td style="color:#38bdf8; font-weight:800;">${p.score} ball</td>
      <td>
        ${p.finished ? '<span style="color:#10b981; font-weight:600;">Yakunladi</span>' : '<span style="color:#38bdf8;">Jarayonda...</span>'}
        <button class="btn btn-secondary" style="padding:4px 8px; font-size:11.5px; margin-left:6px;" onclick="showPlayerDetails(${idx})">Tahlil</button>
      </td>
    </tr>
  `).join('');

  return `
    <div class="table-wrap" style="margin-top:0;">
      <table class="res-table">
        <thead>
          <tr>
            <th>O'rin</th>
            <th>Ishtirokchi</th>
            <th>Ishladi</th>
            <th>To'g'ri</th>
            <th>Noto'g'ri</th>
            <th>Sarflangan vaqt</th>
            <th>Ball</th>
            <th>Holat</th>
          </tr>
        </thead>
        <tbody>${rowsHtml}</tbody>
      </table>
    </div>
  `;
}

function showPlayerDetails(idx) {
  const p = latestLeaderboardCache[idx];
  if (!p) return;
  document.getElementById('detailModalTitle').innerHTML = `${formatRankBadge(p.rank)} — ${p.player_name}`;
  if (!p.details || !p.details.length) {
    document.getElementById('detailModalBody').innerHTML = `<p style="color:#94a3b8;">Hali javob yuborilmagan.</p>`;
  } else {
    document.getElementById('detailModalBody').innerHTML = p.details.map(d => `
      <div style="background:#091022; border:1px solid ${d.is_correct ? '#10b981' : '#ef4444'}; border-radius:10px; padding:10px 12px; margin-bottom:8px;">
        <div style="display:flex; justify-content:space-between; font-size:12.5px; margin-bottom:4px;">
          <span style="color:${d.is_correct ? '#6ee7b7' : '#fca5a5'}; font-weight:700;">${d.is_correct ? "✅ To'g'ri" : "❌ Noto'g'ri"}</span>
          <span style="color:#fbbf24;">⏱️ ${d.spent_sec} soniya</span>
        </div>
        <div style="font-size:13.5px; color:#f1f5f9;">${stripQuestionNumber(d.question)}</div>
      </div>
    `).join('');
  }
  document.getElementById('playerDetailModal').classList.add('open');
}

async function openHistoryModal() {
  const res = await fetch('/api/rooms/history');
  const data = await res.json();
  const body = document.getElementById('historyModalBody');
  if (!data.rooms || !data.rooms.length) {
    body.innerHTML = `<p style="color:#94a3b8;">Hali xonalar yaratilmagan.</p>`;
  } else {
    body.innerHTML = data.rooms.map(r => {
      const mInfo = GAME_MODES.find(m => m.id === r.mode);
      return `
        <div style="background:#091022; border:1px solid var(--border); border-radius:12px; padding:12px 14px; margin-bottom:10px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
          <div>
            <strong style="color:#fbbf24; font-size:16px; letter-spacing:1.5px;">${r.room_code}</strong>
            <span style="margin-left:8px; color:#38bdf8; font-weight:600;">${mInfo ? mInfo.title : r.mode}</span>
            <div style="font-size:12.5px; color:#94a3b8; margin-top:4px;">
              Savollar: ${r.count} ta | Ishtirokchilar: ${r.players_count} ta | Holat: ${r.status === 'active' ? 'Faol' : r.status === 'waiting' ? 'Kutilmoqda' : 'Yakunlangan'}
            </div>
          </div>
          <button class="btn btn-primary" style="padding:7px 12px; font-size:12.5px;" onclick="loadSavedRoomMonitor('${r.room_code}')">📊 Statistikani Ko'rish</button>
        </div>
      `;
    }).join('');
  }
  document.getElementById('historyModal').classList.add('open');
}

function showRoomQrAndHeader(code) {
  const joinUrl = `${window.location.origin}/?room=${encodeURIComponent(code)}`;
  const qrApi = `https://api.qrserver.com/v1/create-qr-code/?size=220x220&data=${encodeURIComponent(joinUrl)}`;
  document.getElementById('roomQrImg').src = qrApi;
  document.getElementById('mainRoomCodeText').textContent = code;
}

function copyRoomLink() {
  if (!activeMainRoomCode) return;
  const joinUrl = `${window.location.origin}/?room=${encodeURIComponent(activeMainRoomCode)}`;
  navigator.clipboard.writeText(joinUrl).then(() => {
    alert(`Xona havolasi va kodi (${activeMainRoomCode}) nusxalandi!`);
  });
}

function loadSavedRoomMonitor(code) {
  document.getElementById('historyModal').classList.remove('open');
  activeMainRoomCode = code;
  document.getElementById('mainRoomMonitor').style.display = 'block';
  showRoomQrAndHeader(code);
  clearInterval(mainRoomStatsTimer);
  pollMainRoomStats();
  mainRoomStatsTimer = setInterval(pollMainRoomStats, 2000);
}

/* ================= JONLI XONA ================= */
let activeMainRoomCode = null;
let mainRoomStatsTimer = null;
let lobbyPollTimer = null;
let pendingJoinData = null;

async function createLiveRoomDirectly() {
  const mode = document.getElementById('liveRoomModeSelect').value;
  const count = Math.max(1, Math.min(100, parseInt(document.getElementById('liveRoomCount').value) || 10));
  const preset = document.getElementById('liveRoomTimePreset').value.split(':');
  const time_mode = preset[0];
  const time_sec = parseInt(preset[1]) || 30;
  const topics = Array.from(document.querySelectorAll('.liveTopicChk:checked')).map(c => c.value);

  const rRes = await fetch('/api/room/create', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      host_name: "Admin",
      mode,
      count,
      time_mode,
      time_sec,
      topics
    })
  });
  const rData = await rRes.json();
  if (!rData.ok) {
    alert(rData.error || "Xona ochishda xatolik");
    return;
  }
  activeMainRoomCode = rData.room_code;
  document.getElementById('mainRoomMonitor').style.display = 'block';
  showRoomQrAndHeader(activeMainRoomCode);
  clearInterval(mainRoomStatsTimer);
  pollMainRoomStats();
  mainRoomStatsTimer = setInterval(pollMainRoomStats, 1500);
}

async function startMainRoom() {
  if (!activeMainRoomCode) return;
  await fetch('/api/room/start', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ room_code: activeMainRoomCode })
  });
  document.getElementById('startMainRoomBtn').style.display = 'none';
  pollMainRoomStats();
}

async function pollMainRoomStats() {
  if (!activeMainRoomCode) return;
  try {
    const res = await fetch(`/api/room/stats/${activeMainRoomCode}`);
    const data = await res.json();
    if (!data.ok) return;
    const modeInfo = GAME_MODES.find(m => m.id === data.mode);
    const badge = document.getElementById('mainRoomStatusBadge');
    const startBtn = document.getElementById('startMainRoomBtn');
    if (data.status === 'waiting') {
      badge.innerHTML = `<span class="live-dot"></span> KUTILMOQDA (BOSHLANMAGAN)`;
      startBtn.style.display = 'inline-flex';
    } else if (data.status === 'active') {
      badge.innerHTML = `<span class="live-dot"></span> O'YIN DAVOM ETMOQDA`;
      startBtn.style.display = 'none';
    } else {
      badge.innerHTML = `YOPILGAN`;
      startBtn.style.display = 'none';
    }
    const timeLabel = data.time_mode === 'total' ? `Umumiy ${formatDuration(data.time_sec)}` : `Har savolga ${data.time_sec}s`;
    document.getElementById('mainRoomMetaText').innerHTML =
      `O'yin: <b>${modeInfo ? modeInfo.title : data.mode}</b> | Vaqt: <b>${timeLabel}</b> | Qatnashchilar: <b>${data.players_count} ta</b>`;
    document.getElementById('mainRoomStatsTable').innerHTML = renderLeaderboardHTML(data, activeMainRoomCode);
  } catch (e) {}
}

async function closeMainRoom() {
  if (!activeMainRoomCode) return;
  await fetch('/api/room/close', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ room_code: activeMainRoomCode })
  });
  clearInterval(mainRoomStatsTimer);
  pollMainRoomStats();
}

/* ================= QR SKANER ================= */
let qrVideoStream = null;
let qrScanLoopTimer = null;

async function openQrScannerModal() {
  const modal = document.getElementById('qrScannerModal');
  const video = document.getElementById('qrVideo');
  const statusEl = document.getElementById('qrScanStatus');
  modal.classList.add('open');

  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    statusEl.textContent = "Brauzer kameraga ruxsat bermadi. Xona kodini qo'lda kiriting.";
    return;
  }
  try {
    qrVideoStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
    video.srcObject = qrVideoStream;
    statusEl.textContent = "QR kod qidirilmoqda...";

    if ('BarcodeDetector' in window) {
      const detector = new BarcodeDetector({ formats: ['qr_code'] });
      qrScanLoopTimer = setInterval(async () => {
        try {
          const barcodes = await detector.detect(video);
          if (barcodes && barcodes.length > 0) {
            const raw = barcodes[0].rawValue || '';
            let extracted = raw.trim().toUpperCase();
            if (raw.includes('room=')) {
              const u = new URL(raw);
              extracted = (u.searchParams.get('room') || '').toUpperCase();
            }
            if (extracted) {
              document.getElementById('joinRoomCodeInput').value = extracted;
              closeQrScannerModal();
              document.getElementById('roomPlayerName').focus();
            }
          }
        } catch (e) {}
      }, 400);
    } else {
      statusEl.textContent = "Telefon kamerasi orqali QR kodni skaner qiling yoki 6 xonali kodni kiriting.";
    }
  } catch (err) {
    statusEl.textContent = "Kamerani ochib bo'lmadi. Xona kodini qo'lda kiriting.";
  }
}

function closeQrScannerModal() {
  clearInterval(qrScanLoopTimer);
  if (qrVideoStream) {
    qrVideoStream.getTracks().forEach(t => t.stop());
    qrVideoStream = null;
  }
  document.getElementById('qrScannerModal').classList.remove('open');
}

function leaveWaitingLobby() {
  clearInterval(lobbyPollTimer);
  pendingJoinData = null;
  document.getElementById('waitingLobbyCard').style.display = 'none';
  document.getElementById('jonliTopPanels').style.display = 'grid';
}

/* ================= 6 TA O'YIN ARENASI (AVTO-O'TISH YO'Q) ================= */
let currentGameMode = 'fill_typing';
let gameQuestions = [];
let gameIdx = 0;
let gameCorrect = 0;
let gameWrong = 0;
let gameTotalSpentSec = 0;
let questionStartTimeMs = 0;
let gameTimeMode = 'per_q';
let gameTimeSec = 30;
let gameRemaining = 30;
let gameInterval = null;
let gameLocked = false;
let selectedFillBlock = null;
let totalGameAnswers = {};

let matchLeftSelected = null;
let matchMatchedIds = new Set();

let joinedRoomCode = null;
let joinedPlayerName = null;

function openGameSetup(mode) {
  currentGameMode = mode;
  const info = GAME_MODES.find(m => m.id === mode);
  document.getElementById('modalGameTitle').textContent = `⚙️ ${info ? info.title : "O'yin"}`;
  document.getElementById('gameSetupModal').classList.add('open');
}

function closeGameSetup() {
  document.getElementById('gameSetupModal').classList.remove('open');
}

async function launchSoloGame() {
  const topics = Array.from(document.querySelectorAll('.gameTopicChk:checked')).map(c => c.value);
  let count = Math.max(1, Math.min(100, parseInt(document.getElementById('gameCountInput').value) || 10));
  const preset = document.getElementById('gameTimePreset').value.split(':');
  gameTimeMode = preset[0];
  gameTimeSec = parseInt(preset[1]) || 30;
  closeGameSetup();

  const res = await fetch('/api/questions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ topics, count })
  });
  const data = await res.json();
  joinedRoomCode = null;
  joinedPlayerName = null;
  startArenaWithQuestions(data.questions);
}

async function joinExistingRoom() {
  const code = (document.getElementById('joinRoomCodeInput').value || '').trim().toUpperCase();
  const pName = (document.getElementById('roomPlayerName').value || '').trim();
  if (!code || !pName) {
    alert("Ism-familiyangiz va xona kodini kiriting!");
    return;
  }
  const res = await fetch('/api/room/join', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ room_code: code, player_name: pName })
  });
  const data = await res.json();
  if (!data.ok) {
    alert(data.error || "Xonaga kirishda xatolik");
    return;
  }
  joinedRoomCode = data.room_code;
  joinedPlayerName = data.player_name;
  currentGameMode = data.mode;
  gameTimeMode = data.time_mode || 'per_q';
  gameTimeSec = data.time_sec || 30;

  if (data.status === 'waiting') {
    pendingJoinData = data;
    document.getElementById('jonliTopPanels').style.display = 'none';
    document.getElementById('activeGameArena').style.display = 'none';
    document.getElementById('waitingLobbyCard').style.display = 'block';
    clearInterval(lobbyPollTimer);
    checkLobbyStatus();
    lobbyPollTimer = setInterval(checkLobbyStatus, 1500);
  } else {
    startArenaWithQuestions(data.questions);
  }
}

async function checkLobbyStatus() {
  if (!pendingJoinData) return;
  try {
    const res = await fetch(`/api/room/stats/${pendingJoinData.room_code}`);
    const st = await res.json();
    if (!st.ok) return;
    const names = (st.leaderboard || []).map(p => p.player_name).join(', ');
    document.getElementById('lobbyPlayersList').textContent = `Xonadagi ishtirokchilar (${st.players_count} ta): ${names}`;
    if (st.status === 'active') {
      clearInterval(lobbyPollTimer);
      document.getElementById('waitingLobbyCard').style.display = 'none';
      const qs = pendingJoinData.questions;
      pendingJoinData = null;
      startArenaWithQuestions(qs);
    } else if (st.status === 'closed') {
      clearInterval(lobbyPollTimer);
      alert("Xona yakunlandi.");
      leaveWaitingLobby();
    }
  } catch (e) {}
}

function startArenaWithQuestions(qs) {
  gameQuestions = qs || [];
  gameIdx = 0;
  gameCorrect = 0;
  gameWrong = 0;
  gameTotalSpentSec = 0;
  totalGameAnswers = {};

  const info = GAME_MODES.find(m => m.id === currentGameMode);
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.getElementById('waitingLobbyCard').style.display = 'none';
  document.getElementById('activeGameArena').style.display = 'block';
  document.getElementById('gameActiveTitle').textContent = info ? `${info.icon} ${info.title}` : "Tarmoq O'yini";

  clearInterval(gameInterval);
  if (gameTimeMode === 'total') {
    document.getElementById('gameTotalNav').style.display = 'flex';
    document.getElementById('gameTotalControls').style.display = 'flex';
    document.getElementById('gameNextPerQWrap').style.display = 'none';
    gameRemaining = gameTimeSec;
    updateTimerDisplay('gameTimer', gameRemaining);
    gameInterval = setInterval(() => {
      gameRemaining--;
      updateTimerDisplay('gameTimer', gameRemaining);
      if (gameRemaining <= 0) {
        clearInterval(gameInterval);
        finishTotalGameEarly();
      }
    }, 1000);
  } else {
    document.getElementById('gameTotalNav').style.display = 'none';
    document.getElementById('gameTotalControls').style.display = 'none';
  }

  renderGameStep();
}

function exitGame() {
  clearInterval(gameInterval);
  document.getElementById('activeGameArena').style.display = 'none';
  if (joinedRoomCode) {
    document.getElementById('jonliTopPanels').style.display = 'grid';
    switchTab('jonli', document.querySelectorAll('.nav-btn')[5]);
  } else {
    switchTab('oyinlar', document.querySelectorAll('.nav-btn')[4]);
  }
}

function nextPerQGameStep() {
  gameIdx++;
  renderGameStep();
}

function renderGameTotalNav() {
  const nav = document.getElementById('gameTotalNav');
  nav.innerHTML = gameQuestions.map((_, i) => {
    const isCurr = i === gameIdx ? 'current' : '';
    const isAns = totalGameAnswers[i] !== undefined ? 'answered' : '';
    return `<button class="q-nav-dot ${isCurr} ${isAns}" onclick="jumpToTotalGame(${i})">•</button>`;
  }).join('');
}

function jumpToTotalGame(i) {
  gameIdx = i;
  renderGameStep();
}

function navigateTotalGame(delta) {
  const next = gameIdx + delta;
  if (next >= 0 && next < gameQuestions.length) {
    gameIdx = next;
    renderGameStep();
  }
}

async function finishTotalGameEarly() {
  clearInterval(gameInterval);
  gameCorrect = 0;
  gameWrong = 0;
  for (let i = 0; i < gameQuestions.length; i++) {
    const ans = totalGameAnswers[i];
    const isOk = Boolean(ans && ans.isCorrect);
    if (isOk) gameCorrect++;
    else gameWrong++;
    if (joinedRoomCode && joinedPlayerName) {
      await fetch('/api/room/report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          room_code: joinedRoomCode,
          player_name: joinedPlayerName,
          is_correct: isOk,
          spent_sec: Math.max(1, Math.round((gameTimeSec - gameRemaining) / Math.max(1, gameQuestions.length))),
          q_text: stripQuestionNumber(gameQuestions[i].question),
          current_q: i + 1,
          finished: (i === gameQuestions.length - 1)
        })
      });
    }
  }
  gameTotalSpentSec = Math.max(1, gameTimeSec - gameRemaining);
  gameIdx = gameQuestions.length;
  renderGameStep();
}

function getSpentSecondsForCurrentQ() {
  const diff = Math.round((Date.now() - questionStartTimeMs) / 1000);
  return Math.max(1, Math.min(gameTimeSec, diff));
}

async function sendRoomProgress(isCorrect, qText, isFinished) {
  const spent = getSpentSecondsForCurrentQ();
  gameTotalSpentSec += spent;
  if (!joinedRoomCode || !joinedPlayerName) return;
  try {
    await fetch('/api/room/report', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        room_code: joinedRoomCode,
        player_name: joinedPlayerName,
        is_correct: isCorrect,
        spent_sec: spent,
        q_text: stripQuestionNumber(qText),
        current_q: gameIdx + 1,
        finished: isFinished
      })
    });
  } catch (e) {}
}

async function renderGameStep() {
  if (gameTimeMode === 'per_q') {
    clearInterval(gameInterval);
  }
  if (gameIdx >= gameQuestions.length) {
    clearInterval(gameInterval);
    document.getElementById('gameTotalNav').style.display = 'none';
    document.getElementById('gameTotalControls').style.display = 'none';
    document.getElementById('gameNextPerQWrap').style.display = 'none';
    const pct = gameQuestions.length ? Math.round((gameCorrect / gameQuestions.length) * 100) : 0;
    let rankBanner = '';
    if (joinedRoomCode) {
      try {
        const sRes = await fetch(`/api/room/stats/${joinedRoomCode}`);
        const sData = await sRes.json();
        if (sData.ok) {
          const me = sData.leaderboard.find(x => x.player_name === joinedPlayerName);
          if (me) {
            rankBanner = `<div style="margin:12px 0;">Natijangiz: ${formatRankBadge(me.rank)}</div>`;
          }
        }
      } catch (e) {}
    }
    document.getElementById('gameDynamicBody').innerHTML = `
      <div style="text-align:center; padding:20px;">
        <h2 style="font-size:24px; color:#10b981; margin-bottom:10px;">🏆 Yakunlandi!</h2>
        ${rankBanner}
        <p style="font-size:16px; color:#e2e8f0; margin-bottom:18px;">
          To'g'ri: <b>${gameCorrect}</b> | Noto'g'ri: <b>${gameWrong}</b> | Sarflangan vaqt: <b>${formatDuration(gameTotalSpentSec)}</b> (${pct}%)
        </p>
        <button class="btn btn-primary" onclick="exitGame()">← Orqaga Qaytish</button>
      </div>
    `;
    document.getElementById('gameFeedback').innerHTML = '';
    return;
  }

  gameLocked = false;
  selectedFillBlock = null;
  matchLeftSelected = null;
  matchMatchedIds = new Set();
  questionStartTimeMs = Date.now();
  document.getElementById('gameNextPerQWrap').style.display = 'none';

  const q = gameQuestions[gameIdx];
  const cleanQ = stripQuestionNumber(q.question);
  document.getElementById('gameActiveProgress').textContent = `Faol jarayon`;
  document.getElementById('gameQTopic').textContent = q.topic;
  document.getElementById('gameFeedback').innerHTML = '';

  if (gameTimeMode === 'total') {
    renderGameTotalNav();
  }

  const body = document.getElementById('gameDynamicBody');
  const letters = ['A', 'B', 'C', 'D'];

  if (currentGameMode === 'classic_test') {
    const prevChoice = totalGameAnswers[gameIdx] ? totalGameAnswers[gameIdx].choiceIdx : null;
    document.getElementById('gameQText').textContent = cleanQ;
    body.innerHTML = `
      <div class="options-grid" id="gameOptionsGrid">
        ${q.options.map((opt, i) => `<button class="opt-btn ${prevChoice === i ? 'selected-ans' : ''}" onclick="checkClassicArenaOption(${i}, this)"><b>${letters[i]})</b> ${opt}</button>`).join('')}
      </div>
    `;
  } else if (currentGameMode === 'fill_typing') {
    document.getElementById('gameQText').textContent = "Tushirib qoldirilgan tarmoq atamasi yoki port raqamini klaviaturadan yozing:";
    const parts = q.typing_parts || [q.sql_answer];
    const ansCount = (q.typing_answers || []).length;
    const prevVals = (totalGameAnswers[gameIdx] && totalGameAnswers[gameIdx].inputs) || [];
    let sentenceHtml = '';
    for (let i = 0; i < parts.length; i++) {
      sentenceHtml += `<span>${parts[i]}</span>`;
      if (i < ansCount) {
        sentenceHtml += `<input type="text" class="blank-keyboard-input" id="typingBlank_${i}" value="${prevVals[i] || ''}" autocomplete="off" spellcheck="false" placeholder="...">`;
      }
    }
    body.innerHTML = `
      <div class="typing-sentence-box">${sentenceHtml}</div>
      <button class="btn btn-success" style="margin-top:10px;" onclick="checkTypingBlanks()">✅ Saqlash / Tekshirish</button>
    `;
    setTimeout(() => {
      const firstInp = document.getElementById('typingBlank_0');
      if (firstInp) firstInp.focus();
    }, 40);
  } else if (currentGameMode === 'fill_blocks') {
    document.getElementById('gameQText').textContent = "Bo'sh o'ringa mos keluvchi tarmoq blokini tanlang:";
    const prevChoice = totalGameAnswers[gameIdx] ? totalGameAnswers[gameIdx].choice : null;
    if (prevChoice) selectedFillBlock = prevChoice;
    body.innerHTML = `
      <div class="code-box" style="font-size:17px; color:#fbbf24;">${q.blanked_sql}</div>
      <div id="fillBlocksPool" class="blocks-pool">
        ${q.blank_options.map(blk => `<div class="sql-chip ${prevChoice === blk ? 'selected' : ''}" onclick="selectFillBlock('${blk.replace(/'/g, "\\'")}', this)">${blk}</div>`).join('')}
      </div>
      <button class="btn btn-success" style="margin-top:12px;" onclick="checkFillBlock()">✅ Saqlash / Tekshirish</button>
    `;
  } else if (currentGameMode === 'net_match') {
    document.getElementById('gameQText').textContent = "Chap tomondagi protokol/qurilmani bosing va o'ng tomondagi vazifasiga ulang:";
    body.innerHTML = `
      <div class="match-grid">
        <div class="match-col" id="matchLeftCol">
          ${q.match.left.map(item => `<div class="match-item" id="mLeft_${item.id}" onclick="pickMatchLeft(${item.id})"><b>${item.code}</b></div>`).join('')}
        </div>
        <div class="match-col" id="matchRightCol">
          ${q.match.right.map(item => `<div class="match-item" id="mRight_${item.id}" onclick="pickMatchRight(${item.id})">${item.desc}</div>`).join('')}
        </div>
      </div>
    `;
  } else if (currentGameMode === 'troubleshooter') {
    document.getElementById('gameQText').textContent = "Tarmoq muammosi yoki konfiguratsiya xatosini to'g'rilab yozing:";
    const prevVal = (totalGameAnswers[gameIdx] && totalGameAnswers[gameIdx].written) || '';
    body.innerHTML = `
      <div class="warn-callout" style="font-size:15px;">${q.buggy_prompt}</div>
      <input type="text" id="bugFixInput" class="input-field" style="font-size:16px; font-weight:700; margin-top:8px;" value="${prevVal}" placeholder="To'g'ri qiymatni yozing...">
      <button class="btn btn-success" style="margin-top:12px;" onclick="checkBugFixer()">✅ Tekshirish</button>
    `;
  } else if (currentGameMode === 'packet_sim') {
    const sim = q.sim;
    const ths = sim.headers.map(h => `<th>${h}</th>`).join('');
    const trs = sim.rows.map(r => `<tr>${r.map(v => `<td>${v}</td>`).join('')}</tr>`).join('');
    const prevOpt = totalGameAnswers[gameIdx] ? totalGameAnswers[gameIdx].choice : null;
    document.getElementById('gameQText').textContent = `${sim.title} — ${sim.query}`;
    body.innerHTML = `
      <div class="table-wrap" style="margin-bottom:12px;">
        <table class="res-table"><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table>
      </div>
      <div class="options-grid" id="gameOptionsGrid">
        ${sim.options.map((opt, i) => `<button class="opt-btn ${prevOpt === opt ? 'selected-ans' : ''}" onclick="checkTableSimOption('${opt.replace(/'/g, "\\'")}', '${sim.answer.replace(/'/g, "\\'")}', this)"><b>${letters[i]})</b> ${opt}</button>`).join('')}
      </div>
    `;
  } else {
    const prevBool = totalGameAnswers[gameIdx] ? totalGameAnswers[gameIdx].boolVal : null;
    document.getElementById('gameQText').textContent = `Savol: "${cleanQ}" — Quyidagi javob to'g'rimi?`;
    body.innerHTML = `
      <div class="code-box" style="font-size:17px; color:#38bdf8;">${q.tf_sql}</div>
      <div class="options-grid" id="gameOptionsGrid">
        <button class="opt-btn ${prevBool === true ? 'selected-ans' : ''}" onclick="checkTrueFalseOption(true, this)">✅ TO'G'RI</button>
        <button class="opt-btn ${prevBool === false ? 'selected-ans' : ''}" onclick="checkTrueFalseOption(false, this)">❌ NOTO'G'RI</button>
      </div>
    `;
  }

  if (gameTimeMode === 'per_q') {
    gameRemaining = gameTimeSec;
    updateTimerDisplay('gameTimer', gameRemaining);
    gameInterval = setInterval(() => {
      gameRemaining--;
      updateTimerDisplay('gameTimer', gameRemaining);
      if (gameRemaining <= 0) {
        clearInterval(gameInterval);
        handleGameTimeout();
      }
    }, 1000);
  }
}

function revealPerQNextButton() {
  if (gameTimeMode === 'per_q') {
    document.getElementById('gameNextPerQWrap').style.display = 'block';
  }
}

function checkClassicArenaOption(chosenIdx, btn) {
  const q = gameQuestions[gameIdx];
  const isOk = chosenIdx === q.correct;
  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: isOk, choiceIdx: chosenIdx };
    document.querySelectorAll('#gameOptionsGrid .opt-btn').forEach(b => b.classList.remove('selected-ans'));
    btn.classList.add('selected-ans');
    renderGameTotalNav();
    return;
  }
  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);
  const btns = document.querySelectorAll('#gameOptionsGrid .opt-btn');
  btns[q.correct].classList.add('correct');
  if (isOk) {
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri!</div>`;
  } else {
    gameWrong++;
    btn.classList.add('wrong');
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'ri javob: <code>${q.options[q.correct]}</code></div>`;
  }
  sendRoomProgress(isOk, q.question, gameIdx + 1 >= gameQuestions.length);
  revealPerQNextButton();
}

function checkTypingBlanks() {
  const q = gameQuestions[gameIdx];
  const expected = q.typing_answers || [];
  let allMatch = true;
  const userInputs = [];
  for (let i = 0; i < expected.length; i++) {
    const inp = document.getElementById(`typingBlank_${i}`);
    const val = (inp ? inp.value : '').trim().replace(/\s+/g, ' ').toUpperCase();
    userInputs.push(inp ? inp.value : '');
    const exp = expected[i].trim().replace(/\s+/g, ' ').toUpperCase();
    if (val !== exp) allMatch = false;
  }

  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: allMatch, inputs: userInputs };
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">💾 Javobingiz saqlandi!</div>`;
    renderGameTotalNav();
    return;
  }

  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);

  if (allMatch) {
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ Mukammal! To'g'ri javob: <code>${expected.join(' / ')}</code></div>`;
  } else {
    gameWrong++;
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'ri javob: <code>${expected.join(' / ')}</code></div>`;
  }
  sendRoomProgress(allMatch, q.question, gameIdx + 1 >= gameQuestions.length);
  revealPerQNextButton();
}

function selectFillBlock(val, el) {
  selectedFillBlock = val;
  document.querySelectorAll('#fillBlocksPool .sql-chip').forEach(c => c.classList.remove('selected'));
  el.classList.add('selected');
}

function checkFillBlock() {
  if (!selectedFillBlock) return;
  const q = gameQuestions[gameIdx];
  const isOk = selectedFillBlock.toUpperCase() === q.blank_answer.toUpperCase();

  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: isOk, choice: selectedFillBlock };
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">💾 Tanlovingiz saqlandi!</div>`;
    renderGameTotalNav();
    return;
  }

  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);

  if (isOk) {
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri!</div>`;
  } else {
    gameWrong++;
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'ri javob: <code>${q.blank_answer}</code></div>`;
  }
  sendRoomProgress(isOk, q.blanked_sql, gameIdx + 1 >= gameQuestions.length);
  revealPerQNextButton();
}

function pickMatchLeft(id) {
  if (gameLocked || matchMatchedIds.has(id)) return;
  matchLeftSelected = id;
  document.querySelectorAll('#matchLeftCol .match-item').forEach(el => el.classList.remove('active-pick'));
  document.getElementById(`mLeft_${id}`).classList.add('active-pick');
}

function pickMatchRight(rightId) {
  if (gameLocked || matchLeftSelected === null || matchMatchedIds.has(rightId)) return;
  const leftId = matchLeftSelected;
  const leftEl = document.getElementById(`mLeft_${leftId}`);
  const rightEl = document.getElementById(`mRight_${rightId}`);

  if (leftId === rightId) {
    matchMatchedIds.add(leftId);
    leftEl.classList.remove('active-pick');
    leftEl.classList.add('matched-ok');
    rightEl.classList.add('matched-ok');
    matchLeftSelected = null;

    if (matchMatchedIds.size === 4) {
      gameLocked = true;
      if (gameTimeMode === 'total') {
        totalGameAnswers[gameIdx] = { isCorrect: true };
        document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ Barcha juftliklar to'g'ri moslashtirildi!</div>`;
        renderGameTotalNav();
        return;
      }
      clearInterval(gameInterval);
      gameCorrect++;
      document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ Barcha juftliklar to'g'ri moslashtirildi!</div>`;
      sendRoomProgress(true, "Protokol va Portlarni Moslashtirish", gameIdx + 1 >= gameQuestions.length);
      revealPerQNextButton();
    }
  } else {
    rightEl.classList.add('matched-err');
    setTimeout(() => rightEl.classList.remove('matched-err'), 450);
  }
}

function checkBugFixer() {
  const q = gameQuestions[gameIdx];
  const rawUser = document.getElementById('bugFixInput').value;
  const userVal = rawUser.trim().replace(/\s+/g, ' ').toUpperCase();
  const targetVal = q.buggy_answer.trim().replace(/\s+/g, ' ').toUpperCase();
  const isOk = userVal === targetVal;

  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: isOk, written: rawUser };
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">💾 Javob saqlandi!</div>`;
    renderGameTotalNav();
    return;
  }

  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);

  if (isOk) {
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ Ajoyib! Xato muvaffaqiyatli tuzatildi.</div>`;
  } else {
    gameWrong++;
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'ri javob: <code>${q.buggy_answer}</code></div>`;
  }
  sendRoomProgress(isOk, q.buggy_prompt, gameIdx + 1 >= gameQuestions.length);
  revealPerQNextButton();
}

function checkTableSimOption(chosen, expected, btn) {
  const isOk = chosen === expected;
  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: isOk, choice: chosen };
    document.querySelectorAll('#gameOptionsGrid .opt-btn').forEach(b => b.classList.remove('selected-ans'));
    btn.classList.add('selected-ans');
    renderGameTotalNav();
    return;
  }

  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);
  const q = gameQuestions[gameIdx];
  if (isOk) {
    btn.classList.add('correct');
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri natija!</div>`;
  } else {
    btn.classList.add('wrong');
    gameWrong++;
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'ri natija: <code>${expected}</code></div>`;
  }
  sendRoomProgress(isOk, q.sim.query, gameIdx + 1 >= gameQuestions.length);
  revealPerQNextButton();
}

function checkTrueFalseOption(userChoice, btn) {
  const q = gameQuestions[gameIdx];
  const isOk = userChoice === q.tf_is_true;
  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: isOk, boolVal: userChoice };
    document.querySelectorAll('#gameOptionsGrid .opt-btn').forEach(b => b.classList.remove('selected-ans'));
    btn.classList.add('selected-ans');
    renderGameTotalNav();
    return;
  }

  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);
  if (isOk) {
    btn.classList.add('correct');
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri topdingiz!</div>`;
  } else {
    btn.classList.add('wrong');
    gameWrong++;
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'ri javob: <code>${q.sql_answer}</code></div>`;
  }
  sendRoomProgress(isOk, q.question, gameIdx + 1 >= gameQuestions.length);
  revealPerQNextButton();
}

function handleGameTimeout() {
  if (gameLocked || gameTimeMode === 'total') return;
  gameLocked = true;
  gameWrong++;
  const q = gameQuestions[gameIdx];
  document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>⏰ Vaqt tugadi!</strong>To'g'ri javob: <code>${q.sql_answer}</code></div>`;
  sendRoomProgress(false, q.question, gameIdx + 1 >= gameQuestions.length);
  revealPerQNextButton();
}

function updateTimerDisplay(elId, sec) {
  const el = document.getElementById(elId);
  const m = String(Math.floor(sec / 60)).padStart(2, '0');
  const s = String(sec % 60).padStart(2, '0');
  el.textContent = `${m}:${s}`;
  if (sec <= 7) el.classList.add('danger');
  else el.classList.remove('danger');
}

/* ================= KIRISH ================= */
async function checkTeacherAuth() {
  const res = await fetch('/api/teacher/status');
  const data = await res.json();
  document.getElementById('teacherLoginCard').style.display = data.authenticated ? 'none' : 'block';
  document.getElementById('teacherDashboard').style.display = data.authenticated ? 'block' : 'none';
}

async function teacherLogin() {
  const login = document.getElementById('teacherLoginInput').value;
  const password = document.getElementById('teacherPassInput').value;
  const res = await fetch('/api/teacher/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ login, password })
  });
  const data = await res.json();
  if (!data.ok) {
    document.getElementById('teacherLoginMsg').innerHTML = `<div class="error-banner">${data.error}</div>`;
  } else {
    document.getElementById('teacherLoginMsg').innerHTML = '';
    checkTeacherAuth();
  }
}

async function teacherLogout() {
  await fetch('/api/teacher/logout', { method: 'POST' });
  checkTeacherAuth();
}

async function submitNewQuestion() {
  const payload = {
    topic: document.getElementById('addTopic').value,
    question: document.getElementById('addQText').value,
    opt_a: document.getElementById('addOptA').value,
    opt_b: document.getElementById('addOptB').value,
    opt_c: document.getElementById('addOptC').value,
    opt_d: document.getElementById('addOptD').value,
    correct: parseInt(document.getElementById('addCorrect').value)
  };
  const res = await fetch('/api/add_question', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  const data = await res.json();
  const msg = document.getElementById('addQMsg');
  if (!data.ok) {
    msg.innerHTML = `<div class="error-banner">${data.error}</div>`;
  } else {
    msg.innerHTML = `<div class="success-banner">✅ Savol bazaga qo'shildi!</div>`;
    ['addQText', 'addOptA', 'addOptB', 'addOptC', 'addOptD'].forEach(id => document.getElementById(id).value = '');
  }
}

async function changeAdminCredentials() {
  const new_login = document.getElementById('newAdminLogin').value.trim();
  const new_password = document.getElementById('newAdminPass').value.trim();
  const res = await fetch('/api/teacher/change_credentials', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ new_login, new_password })
  });
  const data = await res.json();
  const msg = document.getElementById('credChangeMsg');
  if (!data.ok) {
    msg.innerHTML = `<div class="error-banner">${data.error}</div>`;
  } else {
    msg.innerHTML = `<div class="success-banner">✅ Yangi login va parol muvaffaqiyatli saqlandi!</div>`;
    document.getElementById('newAdminLogin').value = '';
    document.getElementById('newAdminPass').value = '';
  }
}

window.addEventListener('DOMContentLoaded', () => {
  initMenus();

  const urlParams = new URLSearchParams(window.location.search);
  const roomParam = urlParams.get('room');
  if (roomParam) {
    document.getElementById('joinRoomCodeInput').value = roomParam.trim().toUpperCase();
    const jonliBtn = document.querySelectorAll('.nav-btn')[5];
    switchTab('jonli', jonliBtn);
    setTimeout(() => {
      document.getElementById('roomPlayerName').focus();
    }, 150);
  }
});
</script>
</body>
</html>
'''

@app.route("/")
def index():
    return render_template_string(
        HTML_TEMPLATE,
        topics=TOPICS,
        lessons=LESSONS_DATA,
        ref_guide=REFERENCE_GUIDE_DATA,
        game_modes=GAME_MODES
    )

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
