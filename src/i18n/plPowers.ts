import { BuildId } from '../powers/builds';

/** Cards, pairs, builds and numbers in Polish, in the order of the English lists in `src/powers`. */
export const PL_POWERS: Readonly<Record<string, string>> = {
  Turbocharger: 'Turbosprężarka',
  '+30 km/h top speed & +30% acceleration per stack.':
    '+30 km/h prędkości maksymalnej i +30% przyspieszenia za poziom.',
  'Sticky Tires': 'Lepkie opony',
  '+12% tire grip per stack.': '+12% przyczepności opon za poziom.',
  'Generous Meter': 'Hojny taksometr',
  '+12% pickup time bonus per stack.': '+12% premii czasowej za odbiór pasażera za poziom.',
  'Smooth Operator': 'Szofer pierwsza klasa',
  'Safety penalties −20% per stack, and a ride without a crash is rated 8% better.':
    'Kary za bezpieczeństwo −20% za poziom, a kurs bez stłuczki ma ocenę lepszą o 8%.',
  'Show-Off': 'Popisywacz',
  'Style points +20% per stack.': 'Punkty stylu +20% za poziom.',
  'Air Freshener': 'Choinka zapachowa',
  'A ride without a crash gives +4 s per stack.': 'Kurs bez stłuczki daje +4 s za poziom.',
  'Tip Jar': 'Słoik na napiwki',
  'Passenger tips +25% per stack.': 'Napiwki pasażerów +25% za poziom.',
  'Quick Hands': 'Szybkie ręce',
  'Rolling pickups & drop-offs at up to 8 m/s.': 'Zabieraj i wysadzaj pasażerów w ruchu, do 8 m/s.',
  'Loud Horn': 'Głośny klakson',
  'Horn (H) makes traffic ahead swerve aside strongly.':
    'Klakson (H) sprawia, że auta przed tobą gwałtownie zjeżdżają na bok.',
  'Bulldozer Bumper': 'Zderzak buldożera',
  '+60% car mass, and the engine keeps its pull. Traffic flies away without slowing you, −50% traffic hit penalty.':
    '+60% masy auta, a silnik nie traci mocy. Auta odlatują, nie zwalniając cię, a kara za ich potrącenie spada o 50%.',
  'Lucky Charm': 'Talizman',
  'Power drafts offer 4 cards instead of 3.': 'Przy wyborze mocy dostajesz 4 karty zamiast 3.',
  'Roll Cage': 'Klatka bezpieczeństwa',
  'Never flips. Auto-righting is instant & free. −30% car damage taken.':
    'Taksówka nigdy nie dachuje. Stawanie na koła jest natychmiastowe i darmowe. Uszkodzenia auta −30%.',
  'Local Knowledge': 'Znajomość okolicy',
  'Full speed off-road, and the arrow shows the straight way across.':
    'Pełna prędkość poza drogą, a strzałka pokazuje drogę na przełaj.',
  'Padded Bumper': 'Miękki zderzak',
  'Hitting a pedestrian damages the car 75% less.':
    'Potrącenie pieszego uszkadza auto o 75% mniej.',
  "Mechanic's Discount": 'Zniżka u mechanika',
  'Shop prices −15% and garage repairs −25% per stack.':
    'Ceny w sklepie −15% i naprawy w warsztacie −25% za poziom.',
  'Chain Reaction': 'Reakcja łańcuchowa',
  'The delivery combo climbs to ×3 instead of ×2, and lasts 15 s between rides instead of 8 s.':
    'Kombo kursów rośnie do ×3 zamiast ×2 i trwa między kursami 15 s zamiast 8 s.',
  'Double Booking': 'Podwójna rezerwacja',
  'Room for a second passenger.': 'Miejsce dla drugiego pasażera.',
  'Celebrity Chauffeur': 'Szofer gwiazd',
  'Celebrities spawn 5× more often and always pay ×4 cash.':
    'Celebryci pojawiają się 5× częściej i zawsze płacą ×4 gotówki.',
  'Midas Meter': 'Taksometr Midasa',
  'Every 3rd delivery pays TRIPLE cash and TRIPLE time bonus.':
    'Co 3. kurs daje POTRÓJNĄ gotówkę i POTRÓJNĄ premię czasową.',
  'Coffee Thermos': 'Termos z kawą',
  '+8 s right now, and +1 s on every delivery per stack.':
    '+8 s od razu i +1 s za każdy kurs za poziom.',
  'Drift King': 'Król driftu',
  'While you drift, abilities reload twice as fast and the clock gains 0.05 s per Heat every second.':
    'Gdy driftujesz, umiejętności ładują się dwa razy szybciej, a zegar zyskuje co sekundę 0,05 s za każdy Żar.',
  'Frequent Flyer': 'Stały pasażer linii',
  'The clock stands still while you are in the air.': 'Zegar stoi, gdy jesteś w powietrzu.',
  'Rush Hour Hero': 'Bohater godzin szczytu',
  'A near miss gives +0.3 s, and 0.1 s more for each Nerve you have.':
    'Przejazd o włos daje +0,3 s i jeszcze 0,1 s za każdy punkt Nerwów.',
  'Time Bank': 'Bank czasu',
  'Seconds delivered under par time are added to your timer at 50%.':
    'Połowa sekund zaoszczędzonych względem czasu wzorcowego wraca na twój zegar.',
  'Second Shift': 'Druga zmiana',
  'First time the timer hits 0, restore +20 s (consumed).':
    'Gdy zegar pierwszy raz dojdzie do 0, wraca +20 s (jednorazowo).',
  'Stunt Show': 'Pokaz kaskaderski',
  'Each jump makes Miles and style count ×1.5 for 5 s. Miles up to ×2, style up to ×3.':
    'Każdy skok mnoży Mile i styl ×1,5 na 5 s. Mile najwyżej ×2, styl najwyżej ×3.',
  'Barn Door Spoiler': 'Spojler jak drzwi od stodoły',
  '+7% steering per stack, and up to +15% grip the faster you go.':
    '+7% skrętności za poziom i do +15% przyczepności, im szybciej jedziesz.',
  'Piggy Bank': 'Skarbonka',
  'Every delivery pays 5% interest on your wallet per stack (up to $15 each).':
    'Każdy kurs daje 5% odsetek od portfela za poziom (najwyżej $15 naraz).',
  'Duct Tape': 'Srebrna taśma',
  'Damage slows you down 50% less per stack, and every delivery tapes 3% back together.':
    'Uszkodzenia spowalniają cię o 50% mniej za poziom, a każdy kurs skleja 3% auta.',
  'Foam Finger': 'Piankowy palec',
  'Points at your next stop. Pick up and drop off from 3 m further away per stack.':
    'Wskazuje następny przystanek. Zabieraj i wysadzaj z odległości większej o 3 m za poziom.',
  'Jump Leads': 'Kable rozruchowe',
  'Ability cooldowns −12% per stack.': 'Czas ładowania umiejętności −12% za poziom.',
  'Rainbow Tires': 'Tęczowe opony',
  'Heat builds 25% faster per stack, and drifting earns +40% style.':
    'Żar rośnie o 25% szybciej za poziom, a drift daje +40% stylu.',
  'Rooftop Billboard': 'Bilbord na dachu',
  'Ads pay $1 for every 80 m you drive, per stack.':
    'Reklama płaci $1 za każde 80 m jazdy, za poziom.',
  'Coin Trail': 'Szlak monet',
  'Every pickup lays 10 coins along your route, $1 each (+5 coins per stack). Get them all for +3 s.':
    'Każdy odbiór rozkłada na trasie 10 monet po $1 (+5 monet za poziom). Zbierz wszystkie, a dostaniesz +3 s.',
  'CB Radio': 'CB-radio',
  'Truckers clear the road for you: 20% less traffic per stack.':
    'Tirowcy robią ci miejsce: 20% mniej ruchu za poziom.',
  'Drag Chute': 'Spadochron hamujący',
  'Braking above 60 km/h is 90% stronger. The parachute helps.':
    'Hamowanie powyżej 60 km/h jest o 90% mocniejsze. Pomaga spadochron.',
  'Bubble Wrap': 'Folia bąbelkowa',
  '+1 Wrap at every pickup. A Wrap that pops also fixes 2% of the car.':
    '+1 Folia przy każdym odbiorze. Pękająca Folia naprawia też 2% auta.',
  'Dashcam Channel': 'Kanał z kamerki',
  'A near miss pays $1, and $1 more for every 2 Nerve.':
    'Przejazd o włos płaci $1 i jeszcze $1 za każde 2 punkty Nerwów.',
  'Flint Tires': 'Krzesiwo w oponach',
  'End a drift for a boost of 0.2 s per Heat.':
    'Zakończ drift, a dostaniesz dopalenie: 0,2 s za każdy Żar.',
  Windsock: 'Rękaw lotniskowy',
  'Tuck in behind a car for 1.2 s, then slingshot past it with a 1.5 s boost.':
    'Trzymaj się za autem przez 1,2 s, a potem wystrzel obok niego z dopaleniem na 1,5 s.',
  'Last Orders Bell': 'Dzwonek na ostatni kurs',
  'Under 20 s on the clock: +20% top speed, +30% acceleration and +50% cash.':
    'Gdy zegar pokazuje mniej niż 20 s: +20% prędkości maksymalnej, +30% przyspieszenia i +50% gotówki.',
  'Storm Umbrella': 'Parasol na burzę',
  'Rain, rush hour and road works pay +60% cash, and rain is no longer slippery.':
    'Deszcz, godziny szczytu i roboty drogowe płacą +60% gotówki, a deszcz już nie jest śliski.',
  'Crash Test Dummy': 'Manekin z testów',
  'Every wreck pays $1 more, and another $1 for every 40 Scrap, up to $4.':
    'Każde skasowane auto płaci o $1 więcej i jeszcze o $1 za każde 40 Złomu, najwyżej o $4.',
  'Holiday Luggage': 'Bagaż na wakacje',
  'Rides over 1.2 km: +5 s when you pick them up and +50% cash when you deliver.':
    'Kursy powyżej 1,2 km: +5 s przy odbiorze i +50% gotówki na miejscu.',
  'Five-Star Rating': 'Pięć gwiazdek',
  'Each A or S grade in a row adds a star worth +8% cash, up to ten. A lower grade costs two.':
    'Każda kolejna ocena A lub S z rzędu dodaje gwiazdkę wartą +8% gotówki, najwyżej dziesięć. Niższa ocena zabiera dwie.',
  'Wrong-Way License': 'Prawo jazdy pod prąd',
  'In the oncoming lane: +15% speed and acceleration, $1 a second, and near misses give 2 Nerve.':
    'Na przeciwnym pasie: +15% prędkości i przyspieszenia, $1 na sekundę, a przejazdy o włos dają 2 punkty Nerwów.',
  'Fuzzy Dice': 'Pluszowe kostki',
  'Every draft comes with a free reroll.':
    'Każdy wybór mocy ma jedno darmowe losowanie kart od nowa.',
  'Wind-Up Key': 'Kluczyk do nakręcania',
  'The shift clock runs 7% slower per stack.': 'Zegar zmiany chodzi o 7% wolniej za poziom.',
  'Bison Horns': 'Rogi żubra',
  'Ram cars at 70 km/h or more: no damage, no penalty, and your combo lives on.':
    'Taranuj auta przy 70 km/h lub szybciej: bez uszkodzeń, bez kary i bez utraty kombo.',
  'Hamster Drive': 'Napęd na chomika',
  '+2% speed and acceleration for each Momentum.':
    '+2% prędkości i przyspieszenia za każdy punkt Rozpędu.',
  'Garden Gnome': 'Krasnal ogrodowy',
  'Fixes 1% of the car every 2.5 s, and adds 1 Wrap every 20 s.':
    'Naprawia 1% auta co 2,5 s i dodaje 1 Folię co 20 s.',
  'Pinball Bumpers': 'Zderzaki z flippera',
  'Walls bounce you back without damage or penalty, and shake 1 Scrap loose.':
    'Ściany odbijają cię bez uszkodzeń i kary, i wytrząsają 1 Złom.',
  'Spring Fist': 'Pięść na sprężynie',
  'Punches the car you are about to hit out of the way. Reloads in 6 s, and 1 s sooner with every wreck.':
    'Wybija z drogi auto, w które zaraz uderzysz. Ładuje się 6 s, o 1 s krócej za każde skasowane auto.',
  'Kopciuch Stove': 'Kopciuch',
  'Burns whatever you smash, cars too: +8% speed and acceleration for 6 s, up to 3 at once.':
    'Pali wszystko, co rozbijesz, auta też: +8% prędkości i przyspieszenia na 6 s, najwyżej 3 naraz.',
  'Fireworks Rack': 'Wyrzutnia fajerwerków',
  'An S grade sets them off: +6 s, and every ability is ready again.':
    'Ocena S ją odpala: +6 s, a wszystkie umiejętności są znów gotowe.',
  'One-Armed Bandit': 'Jednoręki bandyta',
  'Every delivery pulls the lever: win cash, time, a repair, or the $100 jackpot.':
    'Każdy kurs pociąga za wajchę: wygraj gotówkę, czas, naprawę albo główną wygraną $100.',
  'Disco Ball': 'Kula dyskotekowa',
  'Style combos last three times longer and climb to ×5. Heat and Momentum fade three times slower.':
    'Kombo stylu trwa trzy razy dłużej i rośnie do ×5. Żar i Rozpęd opadają trzy razy wolniej.',
  'Moon Springs': 'Księżycowe sprężyny',
  'Half the gravity in the air, and landings never hurt.':
    'W powietrzu połowa grawitacji, a lądowania nigdy nie szkodzą.',
  'Duck Squad': 'Kaczy oddział',
  'Every delivery adds a duck to your convoy, worth +4% cash, up to 8. A crash loses the last one.':
    'Każdy kurs dodaje do konwoju kaczkę wartą +4% gotówki, najwyżej 8. Stłuczka zabiera ostatnią.',
  'Golden Ticket': 'Złoty bilet',
  'Your next 3 drafts hold nothing but rare and legendary cards.':
    'W 3 następnych wyborach mocy trafiają się tylko karty rzadkie i legendarne.',
  'Ejector Seat': 'Fotel katapultowany',
  'Drop off at any speed. Your passenger takes the parachute.':
    'Wysadzaj przy dowolnej prędkości. Pasażer bierze spadochron.',
  'Tractor Beam': 'Promień ściągający',
  'Pick up at any speed, from up to 14 m away.':
    'Zabieraj pasażerów przy dowolnej prędkości, nawet z 14 m.',
  "Newton's Cradle": 'Kołyska Newtona',
  'Using an ability has a 35% chance to make all of them ready again.':
    'Użycie umiejętności ma 35% szans, że wszystkie będą znów gotowe.',
  'Tesla Coil': 'Cewka Tesli',
  'Every 4 s lightning wrecks the nearest car within 16 m. Every 25 Scrap makes it 0.25 s faster, down to 3 s.':
    'Co 4 s piorun kasuje najbliższe auto w promieniu 16 m. Każde 25 Złomu przyspiesza go o 0,25 s, najwyżej do 3 s.',
  'Time Gates': 'Bramki czasu',
  'Two gates on the way to every stop: +2 s, a short boost and 3 Momentum each.':
    'Dwie bramki w drodze do każdego przystanku: każda daje +2 s, krótkie dopalenie i 3 punkty Rozpędu.',
  'Mystery Crate': 'Tajemnicza skrzynia',
  'Opens at once: two random powers. No refunds.':
    'Otwiera się od razu: dwie losowe moce. Zwrotów nie przyjmujemy.',
  'Mini Raxi': 'Mini Raxi',
  'A tiny taxi follows you with fares of its own: every delivery pays 35% again.':
    'Jedzie za tobą malutka taksówka z własnymi kursami: każdy kurs płaci jeszcze raz 35%.',
  'Burnt Rubber': 'Palona guma',
  'Every second of drifting pays $1 for each 2 Heat.':
    'Każda sekunda driftu płaci $1 za każde 2 punkty Żaru.',
  'Hot Rims': 'Gorące felgi',
  'Heat never cools while a passenger is on board, and goes up to 15.':
    'Żar nie stygnie, gdy wieziesz pasażera, i rośnie do 15.',
  'Slide-In Service': 'Obsługa z poślizgu',
  'Drift through a stop and it counts, at any speed. +1 s for every 4 Heat.':
    'Przejedź driftem przez przystanek, a się zaliczy, przy każdej prędkości. +1 s za każde 4 punkty Żaru.',
  Meltdown: 'Stopienie rdzenia',
  'With 10 Heat or more the taxi burns: +50% cash, +10% speed and acceleration, and the cars in your way are wrecked.':
    'Gdy masz co najmniej 10 punktów Żaru, taksówka płonie: +50% gotówki, +10% prędkości i przyspieszenia, a auta na twojej drodze idą do kasacji.',
  'Trampoline Tires': 'Opony z trampoliny',
  'A clean landing throws you up once more, 35% as high (55% with a second stack).':
    'Czyste lądowanie wybija cię jeszcze raz, na 35% wysokości (55% na drugim poziomie).',
  'Air Miles': 'Mile lotnicze',
  '+3% cash for every Mile on this ride, up to +100%.':
    '+3% gotówki za każdą Milę w tym kursie, najwyżej +100%.',
  'Landing Party': 'Desant',
  'A landing after 1 s in the air wrecks the cars around you. The longer the flight, the wider the blast.':
    'Lądowanie po 1 s w powietrzu kasuje auta wokół ciebie. Im dłuższy lot, tym szerszy wybuch.',
  'First Class': 'Pierwsza klasa',
  'Fly over a stop and it counts, for +30% cash.':
    'Przeleć nad przystankiem, a się zaliczy, z +30% gotówki.',
  'Rush Hour FM': 'Radio Korek FM',
  '+20% traffic per stack.': '+20% ruchu za poziom.',
  'Nerves of Steel': 'Nerwy ze stali',
  'A crash takes only half your Nerve, and it goes up to 15.':
    'Stłuczka zabiera tylko połowę Nerwów, a rosną one do 15.',
  'Danger Money': 'Dodatek za ryzyko',
  '+5% cash for each Nerve you arrive with.':
    '+5% gotówki za każdy punkt Nerwów, z którym dojedziesz.',
  'Matador Cape': 'Płachta matadora',
  'Every second car you narrowly miss swerves and wrecks itself.':
    'Co drugie auto, które miniesz o włos, skręca i samo się kasuje.',
  'Bullet Dodge': 'Unik przed kulą',
  'With 10 Nerve every near miss slows the world and the clock for a second.':
    'Gdy masz 10 punktów Nerwów, każdy przejazd o włos spowalnia na sekundę świat i zegar.',
  'Scrap Dealer': 'Skup złomu',
  '+1% cash for every Scrap, up to +100%.': '+1% gotówki za każdy Złom, najwyżej +100%.',
  'Spare Parts': 'Części zamienne',
  'Every 3rd wreck gives +2 s and fixes 2% of the car.':
    'Co 3. skasowane auto daje +2 s i naprawia 2% twojego auta.',
  'Domino Effect': 'Efekt domina',
  'A car you wreck also wrecks the next car it hits.':
    'Skasowane przez ciebie auto kasuje też następne, w które uderzy.',
  'Wrecking Ball': 'Kula wyburzeniowa',
  'A ball on a chain swings out behind you in every drift and wrecks what it meets.':
    'W każdym drifcie wychyla się za tobą kula na łańcuchu i kasuje wszystko, na co trafi.',
  Tailwind: 'Wiatr w plecy',
  'Every boost lasts 50% longer and gives 1 Momentum. A small boost during Nitro or the Rocket makes that one burn longer.':
    'Każde dopalenie trwa o 50% dłużej i daje 1 punkt Rozpędu. Małe dopalenie podczas Nitro lub Rakiety wydłuża tamto.',
  Fotoradar: 'Fotoradar',
  'A speed camera catches your fastest moment on every stretch above 100 km/h. It pays $1 for every 10 km/h over 100, 10% more for each Momentum, and double in a fast corner.':
    'Na każdym odcinku powyżej 100 km/h fotoradar łapie twoją najszybszą chwilę. Płaci $1 za każde 10 km/h ponad 100, o 10% więcej za każdy punkt Rozpędu i podwójnie w szybkim zakręcie.',
  'Sound Barrier': 'Bariera dźwięku',
  'At 10 Momentum the clock runs 40% slower for as long as you keep it.':
    'Przy 10 punktach Rozpędu zegar chodzi o 40% wolniej, dopóki je trzymasz.',
  'Egg Timer': 'Minutnik do jajek',
  'Every ability you use gives +1 s per stack.': 'Każde użycie umiejętności daje +1 s za poziom.',
  'Static Cling': 'Naelektryzowanie',
  '+6% cash for every ability used on this ride, up to +200%.':
    '+6% gotówki za każdą umiejętność użytą w tym kursie, najwyżej +200%.',
  'Spare Battery': 'Zapasowy akumulator',
  'Every ability stores a second use.': 'Każda umiejętność ma w zapasie drugie użycie.',
  Glovebox: 'Schowek',
  'Room for a third ability.': 'Miejsce na trzecią umiejętność.',
  'Echo Chamber': 'Komora echa',
  'Every ability goes off twice.': 'Każda umiejętność działa dwa razy.',
  'Extra Layer': 'Dodatkowa warstwa',
  '+1 Wrap at every pickup per stack.': '+1 Folia przy każdym odbiorze za poziom.',
  'Sealed Delivery': 'Przesyłka zabezpieczona',
  '+12% cash for every Wrap still on at the drop-off, for up to 12.':
    '+12% gotówki za każdą Folię, która dotrwa do końca kursu, najwyżej za 12.',
  'Green Wave': 'Zielona fala',
  '+2% speed and acceleration for every 8 s without a crash, up to +24%.':
    '+2% prędkości i przyspieszenia za każde 8 s bez stłuczki, najwyżej +24%.',
  'Packing Peanuts': 'Styropianowe chrupki',
  'Wrap stays on after the drop-off.': 'Folia zostaje także po zakończeniu kursu.',
  'Airbag Cannon': 'Armata z poduszek',
  'When a Wrap pops, it blasts the cars around you away. Each one is a wreck.':
    'Gdy Folia pęka, wybuch odrzuca auta wokół ciebie. Każde z nich liczy się jako skasowane.',
  'Money Clip': 'Klips na banknoty',
  '+1% cash for every $15 in your wallet, up to +60%.':
    '+1% gotówki za każde $15 w portfelu, najwyżej +60%.',
  'Coin Magnet': 'Magnes na monety',
  'Coins fly to you, and each is worth $1 more for every $200 in your wallet, up to $5.':
    'Monety lecą do ciebie, a każda jest warta o $1 więcej za każde $200 w portfelu, najwyżej $5.',
  'Money to Burn': 'Pieniądze do spalenia',
  '+1% speed and acceleration for every $40 in your wallet, up to +20%.':
    '+1% prędkości i przyspieszenia za każde $40 w portfelu, najwyżej +20%.',
  'Time Is Money': 'Czas to pieniądz',
  'When the clock runs out, your wallet pays for more: $4 a second at first, a quarter dearer for every 10 s bought.':
    'Gdy zegar się skończy, portfel dokupuje czas: najpierw po $4 za sekundę, a co kupione 10 s o ćwierć drożej.',
  'Folding Seat': 'Składane siedzenie',
  '+1 seat.': '+1 miejsce.',
  'Group Ticket': 'Bilet grupowy',
  '+12% cash for every other passenger on board at a drop-off.':
    '+12% gotówki za każdego innego pasażera na pokładzie, gdy kończysz kurs.',
  'Carpool Lane': 'Pas dla pełnych aut',
  'The clock runs 5% slower for each passenger on board.':
    'Zegar chodzi o 5% wolniej za każdego pasażera na pokładzie.',
  'Party Bus': 'Imprezowy bus',
  '+1 seat, and one stop picks up everyone waiting nearby.':
    '+1 miejsce, a jeden postój zabiera wszystkich, którzy czekają w pobliżu.',
  'Black Cat': 'Czarny kot',
  "Every draft comes with a Devil's Deal.": 'Przy każdym wyborze mocy jest też Diabelski układ.',
  'Fine Print': 'Drobny druk',
  'Your curses only bite half as hard.': 'Twoje klątwy działają o połowę słabiej.',
  "Devil's Tail": 'Diabelski ogon',
  '+8% cash and +2% speed and acceleration for every curse you carry.':
    '+8% gotówki oraz +2% prędkości i przyspieszenia za każdą klątwę, którą masz.',
  'Photo Finish': 'Fotofinisz',
  'A drop-off with less than 10 s left pays double and gives +8 s.':
    'Kurs zakończony, gdy zostało mniej niż 10 s, płaci podwójnie i daje +8 s.',
  Overtime: 'Nadgodziny',
  'Under 20 s the clock runs at half speed.': 'Poniżej 20 s zegar chodzi o połowę wolniej.',
  'Borrowed Time': 'Pożyczony czas',
  'At every drop-off, all time above 45 s is paid out: $3 a second.':
    'Na koniec każdego kursu cały czas ponad 45 s zamienia się w gotówkę: $3 za sekundę.',
  'Club Jacket': 'Klubowa kurtka',
  '+4% cash for every power of the build you own most of.':
    '+4% gotówki za każdą moc z zestawu, którego masz najwięcej.',
  'Nitro Tank': 'Butla nitro',
  'Active: Nitro boost (+63 km/h top speed, 3× the standard acceleration) — usually lasts 3 s, or sometimes randomly 1–5 s. 12 s cooldown.':
    'Aktywna: dopalenie nitro (+63 km/h prędkości maksymalnej, 3× zwykłe przyspieszenie). Zwykle trwa 3 s, czasem losowo od 1 do 5 s. Ładowanie 12 s.',
  Hydraulics: 'Hydraulika',
  'Active: Hop 4 m into the air anywhere! 6 s cooldown.':
    'Aktywna: podskocz 4 m w górę, gdzie tylko chcesz! Ładowanie 6 s.',
  'Ghost Cab': 'Taksówka widmo',
  'Active: 4 s phase through traffic, props & pedestrians with zero damage, unseen by the police. 25 s cooldown.':
    'Aktywna: przez 4 s przenikasz przez auta, przedmioty i pieszych bez żadnych uszkodzeń, a policja cię nie widzi. Ładowanie 25 s.',
  Shockwave: 'Fala uderzeniowa',
  'Active: Blast all traffic within 25 m away (+30 style per car). 18 s cooldown.':
    'Aktywna: odrzuca wszystkie auta w promieniu 25 m (+30 stylu za auto). Ładowanie 18 s.',
  'Flux Capacitor': 'Kondensator strumienia',
  'Active: for 4 s the world and the clock run at 40%, but your taxi does not. 30 s cooldown.':
    'Aktywna: przez 4 s świat i zegar zwalniają do 40%, a twoja taksówka nie. Ładowanie 30 s.',
  'Barrel Roll': 'Beczka',
  'Active: roll sideways, untouchable. Every car you roll past is a near miss. 5 s cooldown.':
    'Aktywna: obrót przez bok, w którym nic ci nie grozi. Każde minięte tak auto to przejazd o włos. Ładowanie 5 s.',
  'Pocket Ramp': 'Kieszonkowa rampa',
  'Active: throws a ramp onto the road ahead. 9 s cooldown.':
    'Aktywna: rzuca rampę na drogę przed tobą. Ładowanie 9 s.',
  'Borrowed Siren': 'Pożyczony kogut',
  'Active: 6 s of blue lights. Everyone pulls over and stops, and patrols take you for police. 18 s cooldown.':
    'Aktywna: 6 s na sygnale. Wszyscy zjeżdżają na bok i stają, a patrole biorą cię za swoich. Ładowanie 18 s.',
  'Yoink Magnet': 'Magnes porywacz',
  'Active: flings the car ahead over your roof for $5 and style. 8 s cooldown.':
    'Aktywna: przerzuca auto z przodu nad twoim dachem za $5 i styl. Ładowanie 8 s.',
  'Bowling Ball': 'Kula do kręgli',
  'Active: rolls a giant ball down the road. $3 per car, and $25 more for a strike of 4. 15 s cooldown.':
    'Aktywna: toczy drogą wielką kulę. $3 za auto i jeszcze $25 za strike, czyli 4 auta. Ładowanie 15 s.',
  'Deep Freeze': 'Głębokie mrożenie',
  'Active: freezes all traffic within 90 m for 5 s. Smash the ice for $3 each. 22 s cooldown.':
    'Aktywna: zamraża na 5 s wszystkie auta w promieniu 90 m. Rozbijaj lód po $3 za sztukę. Ładowanie 22 s.',
  'Snooze Button': 'Drzemka',
  'Active: the shift clock stops for 5 s. 32 s cooldown.':
    'Aktywna: zegar zmiany staje na 5 s. Ładowanie 32 s.',
  'Rocket Booster': 'Rakieta',
  'Active: 2.5 s of rocket, +190 km/h top speed and 5× the standard acceleration. Everything flies out of the way and nothing hurts. 26 s cooldown.':
    'Aktywna: 2,5 s na rakiecie, +190 km/h prędkości maksymalnej i 5× zwykłe przyspieszenie. Wszystko odlatuje ci z drogi i nic nie boli. Ładowanie 26 s.',
  Wormhole: 'Tunel czasoprzestrzenny',
  'Active: jump 150 m ahead along your route. 22 s cooldown.':
    'Aktywna: skok 150 m do przodu po trasie. Ładowanie 22 s.',
  'Monster Raxi': 'Monster Raxi',
  'Active: 8 s on giant wheels. Flatten cars for $3 and style each. 28 s cooldown.':
    'Aktywna: 8 s na olbrzymich kołach. Miażdż auta, każde za $3 i styl. Ładowanie 28 s.',
  'Police Scanner': 'Skaner policyjny',
  'Every patrol car in town shows on the minimap, and patrols notice you speeding from 25% less far per stack.':
    'Każdy radiowóz w mieście widać na minimapie, a patrole zauważają zbyt szybką jazdę z odległości mniejszej o 25% za poziom.',
  'Uncle in Uniform': 'Wujek w mundurze',
  'He knows someone at the station: fines are 30% lower per stack.':
    'Ma znajomości na komendzie: mandaty niższe o 30% za poziom.',
  'Fake Plates': 'Lewe tablice',
  'Once you are out of sight, the police give up 30% sooner.':
    'Gdy znikniesz im z oczu, policja odpuszcza o 30% wcześniej.',
  'Smoke Screen': 'Zasłona dymna',
  'Active: 3 s of thick smoke behind you. The police cannot see through it, unless they are on your bumper. 16 s cooldown.':
    'Aktywna: 3 s gęstego dymu za tobą. Policja nic przez niego nie widzi, chyba że siedzi ci na zderzaku. Ładowanie 16 s.',
  'Oil Slick': 'Plama oleju',
  'Active: spills oil behind you. Police cars spin round on it, and everybody else ends up wrecked. 14 s cooldown.':
    'Aktywna: rozlewa za tobą olej. Radiowozy kręcą na nim bączki, a wszystkie inne auta kończą skasowane. Ładowanie 14 s.',
  'Box of Doughnuts': 'Pudełko pączków',
  'Active: throws doughnuts on the road. The nearest police car on your tail stops and eats for 5 s. 20 s cooldown.':
    'Aktywna: rzuca pączki na drogę. Najbliższy radiowóz na twoim ogonie staje i zajada przez 5 s. Ładowanie 20 s.',
  'Getaway Driver': 'Mistrz ucieczki',
  '+15% top speed and acceleration while the police are after you. Losing them pays $40.':
    '+15% prędkości maksymalnej i przyspieszenia, gdy ściga cię policja. Zgubienie jej daje $40.',
  'Wanted Poster': 'List gończy',
  '+40% cash from a delivery while the police are after you.':
    '+40% gotówki z kursu, gdy ściga cię policja.',
  'Breaking News': 'Z ostatniej chwili',
  'A TV helicopter films you while the police have you in sight. It pays $3 a second.':
    'Helikopter telewizji filmuje cię, dopóki policja ma cię na oku. Płaci $3 na sekundę.',
  'Glass Cannon Engine': 'Szklany silnik',
  '+25% top speed & acceleration.': '+25% prędkości maksymalnej i przyspieszenia.',
  'CURSE: Every crash costs 2 s of timer and +50% car damage taken.':
    'KLĄTWA: Każda stłuczka zabiera 2 s z zegara, a uszkodzenia auta rosną o 50%.',
  'Daredevil License': 'Licencja kaskadera',
  'Style points ×2 and style weight +0.3 for all passengers.':
    'Punkty stylu ×2, a waga stylu +0,3 u wszystkich pasażerów.',
  'CURSE: Safety rating is always 0.': 'KLĄTWA: Ocena bezpieczeństwa to zawsze 0.',
  'Lone Wolf': 'Samotny wilk',
  'Pickup & delivery time bonuses +30%.': 'Premie czasowe za odbiór i zakończenie kursu +30%.',
  'CURSE: Minimap is disabled for the rest of the shift.':
    'KLĄTWA: Do końca zmiany nie ma minimapy.',
  'Loan Shark': 'Lichwiarz',
  '$250 in your wallet, right now.': '$250 do portfela, od razu.',
  'CURSE: The shark bites off 20% of every delivery.':
    'KLĄTWA: Lichwiarz odgryza 20% z każdego kursu.',
  'Vampire Cab': 'Taksówka wampir',
  'Every near miss gives +1.2 s and repairs 1% of the car.':
    'Każdy przejazd o włos daje +1,2 s i naprawia 1% auta.',
  'CURSE: Pickups give 40% less time.': 'KLĄTWA: Odbiór pasażera daje o 40% mniej czasu.',
  'Brick on the Pedal': 'Cegła na gazie',
  '+20% top speed and +40% acceleration.': '+20% prędkości maksymalnej i +40% przyspieszenia.',
  'CURSE: The throttle is stuck. Brake to stop!': 'KLĄTWA: Gaz się zaciął. Żeby stanąć, hamuj!',
  'Fake Mustache': 'Sztuczne wąsy',
  '+35% cash from every delivery.': '+35% gotówki z każdego kursu.',
  'CURSE: No license! Patrols notice you speeding from twice as far, and fines are 50% higher.':
    'KLĄTWA: Bez licencji! Patrole zauważają zbyt szybką jazdę z dwa razy większej odległości, a mandaty są o 50% wyższe.',
  'Ticking Bomb': 'Tykająca bomba',
  '+60% cash from every delivery.': '+60% gotówki z każdego kursu.',
  'CURSE: Every ride is on a fuse. A quarter over par time it blows: −15% condition, −5 s.':
    'KLĄTWA: Każdy kurs ma zapalnik. Ćwierć ponad czas wzorcowy i wybucha: −15% stanu auta, −5 s.',
  // Pairs in the notebook
  'Eternal Flame': 'Wieczny ogień',
  'Heat never drops during a ride, so every drift gives back up to 0.75 s a second.':
    'Żar nie spada podczas kursu, więc każdy drift oddaje do 0,75 s na sekundę.',
  'Swing Dance': 'Tańcząca kula',
  'The ball swings in every drift, and drifting is all you do.':
    'Kula wychyla się w każdym drifcie, a ty nic innego nie robisz.',
  'Moon Landing': 'Lądowanie na Księżycu',
  'One hop becomes a long flight and a second one.':
    'Jeden podskok zamienia się w długi lot, a potem w drugi.',
  Meteor: 'Meteoryt',
  'A wrecking blast on demand, wider with every second of flight.':
    'Niszczący wybuch na zawołanie, tym szerszy, im dłużej lecisz.',
  'Traffic Jam Session': 'Jam session w korku',
  'More cars to miss, and each miss buys time.':
    'Więcej aut do mijania, a każde minięcie kupuje czas.',
  'Ice in the Veins': 'Lód w żyłach',
  '15 Nerve pays +75% on every fare, and one crash takes only half of it.':
    '15 punktów Nerwów daje +75% za każdy kurs, a jedna stłuczka zabiera tylko połowę.',
  'Look, No Hands': 'Patrz, bez trzymanki',
  'Collect Scrap without touching a car.': 'Zbieraj Złom, nie dotykając żadnego auta.',
  'Chain Lightning': 'Burza z piorunami',
  'Lightning wrecks cars in twos, and every third wreck gives 2 s.':
    'Pioruny kasują auta parami, a co trzecie skasowane daje 2 s.',
  'Bull in a Coal Shop': 'Żubr w składzie węgla',
  'Every rammed car burns: +24% speed after three.':
    'Każde staranowane auto trafia do pieca: po trzech +24% prędkości.',
  'No Brakes': 'Bez hamulców',
  'No stop ever breaks the Momentum.': 'Żaden przystanek nie przerywa Rozpędu.',
  'Slipstream Special': 'Specjał z tunelu',
  'Every slipstream makes the running boost longer.':
    'Każda jazda w tunelu aerodynamicznym wydłuża trwające dopalenie.',
  'Time Warp': 'Zagięcie czasu',
  'Momentum survives a corner, so the clock stays slow.':
    'Rozpęd przetrwa zakręt, więc zegar dalej chodzi wolno.',
  'Rolling Thunder': 'Beczka za beczką',
  'Rolls back to back, each past another car.':
    'Beczki jedna po drugiej, a każda obok kolejnego auta.',
  'Double Strike': 'Podwójny strike',
  'Two balls and two chances of a $25 strike.': 'Dwie kule i dwie szanse na strike za $25.',
  'Handle with Care': 'Ostrożnie, szkło',
  'Wrap grows with every pickup and pays every fare.':
    'Folii przybywa przy każdym odbiorze i zarabia na każdym kursie.',
  'Crash Test': 'Test zderzeniowy',
  'Crashing on purpose earns Scrap and costs no rating.':
    'Rozbijanie się celowo daje Złom i nie psuje oceny.',
  'Compound Interest': 'Procent składany',
  'Saving pays interest and raises every fare.':
    'Oszczędzanie daje odsetki i podnosi zapłatę za każdy kurs.',
  'Gold Rush': 'Gorączka złota',
  'Coins come to you, worth up to $5 each.': 'Monety same do ciebie lecą, każda warta nawet $5.',
  'Night Bus': 'Nocny autobus',
  'Every extra passenger pays, and the combo never ends.':
    'Każdy dodatkowy pasażer płaci, a kombo nigdy się nie kończy.',
  'Slide Show': 'Pokaz slajdów',
  'Slide past two stops in one drift.': 'Prześlizgnij się przez dwa przystanki w jednym drifcie.',
  'Bad Luck Club': 'Klub pechowców',
  'A curse in every draft, and each one makes you faster and richer.':
    'Klątwa w każdym wyborze mocy, a każda daje ci prędkość i pieniądze.',
  'Closing Time': 'Zamykamy',
  'The last 20 seconds last twice as long and pay the most.':
    'Ostatnie 20 sekund trwa dwa razy dłużej i płaci najwięcej.',
  'Smoke and Mirrors': 'Dym i lustra',
  'Gone in a cloud, and nobody remembers the plate.':
    'Znikasz w chmurze i nikt nie pamięta tablicy.',
  'Prime Time': 'Najlepszy czas antenowy',
  'Being wanted pays every second, and once more with every fare.':
    'Pościg płaci co sekundę i jeszcze raz przy każdym kursie.',
  'Bonnie and Clyde': 'Bonnie i Clyde',
  'The more they want you, the faster and the richer you get.':
    'Im bardziej cię szukają, tym szybciej jedziesz i tym więcej zarabiasz.',
  // Builds, and the numbers they work with
  Sideways: 'Bokiem',
  'Air Raxi': 'Air Raxi',
  'Close Shave': 'O włos',
  'Wrecking Crew': 'Ekipa rozbiórkowa',
  'Flat Out': 'Gaz do dechy',
  'Button Masher': 'Klikacz',
  'White Gloves': 'Białe rękawiczki',
  'Fat Wallet': 'Gruby portfel',
  'Full House': 'Komplet',
  'Most Wanted': 'Wróg publiczny',
  "Devil's Garage": 'Diabelski warsztat',
  'Last Call': 'Ostatni dzwonek',
  Heat: 'Żar',
  Miles: 'Mile',
  Nerve: 'Nerwy',
  Scrap: 'Złom',
  Momentum: 'Rozpęd',
  Charge: 'Ładunek',
  Wrap: 'Folia',
  'Drift to build it. +1% acceleration each.': 'Rośnie od driftu. +1% przyspieszenia za punkt.',
  'Fly to build it. $1 each at the drop-off, up to $30.':
    'Rosną, gdy lecisz. Na koniec kursu po $1 za każdą, najwyżej $30.',
  'Near misses build it, a crash clears it. +1% cash each.':
    'Rosną od przejazdów o włos, stłuczka je zeruje. +1% gotówki za punkt.',
  'One for every wrecked car, and it never drops.':
    'Jeden za każde skasowane auto i nigdy nie spada.',
  'Stay above 80 km/h to build it. +1% top speed and acceleration each.':
    'Rośnie powyżej 80 km/h. +1% prędkości maksymalnej i przyspieszenia za punkt.',
  'One per ability used on this ride. +1% cash each, up to 20%.':
    'Jeden za każdą umiejętność użytą w tym kursie. +1% gotówki za każdy, najwyżej 20%.',
  'Takes a crash for you. +2 s for each one left at the drop-off.':
    'Przyjmuje stłuczkę za ciebie. +2 s za każdą, która dotrwa do końca kursu.',
};

/** What the words of a build start with in Polish; the endings change with the sentence. */
export const PL_BUILD_STEMS: Readonly<Record<BuildId, readonly string[]>> = {
  sideways: ['Żar'],
  air: ['Mil'],
  shave: ['Nerw'],
  wreck: ['Złom', 'skasow', 'Skasow', 'kasuj', 'kasacj'],
  flat: ['Rozpęd'],
  button: ['Ładun'],
  gloves: ['Foli'],
  wallet: ['portfel'],
  house: ['pasażer', 'Pasażer', 'miejsc', 'Miejsc'],
  wanted: ['policj', 'Policj', 'radiow', 'Radiow', 'patrol'],
  devil: ['klątw'],
  last: ['zegar', 'Zegar'],
};
