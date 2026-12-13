# Your first day with Frappe Rental

From your first sign-in to a finished booking, one small step per page. Every example uses the demo company Nile Rentals, so you can follow along.

**Handout · General · Level 1 · Beginner**

## Contents

1. Welcome to Nile Rentals
2. Words you will meet
3. Sign in and look around
4. Find your way around
5. Getting started: the setup checklist
6. Item, unit and type
7. Add a rental item
8. Add units
9. Add a customer
10. Prices: rate cards
11. Check what is free
12. Make your first booking
13. Hold, confirm, release
14. Read a booking page
15. See it all on the Calendar
16. Hand the item over
17. Take it back
18. Deposit, invoice and payment
19. Change or cancel a booking
20. Your daily routine
21. Get help inside the app
22. A look at Settings
23. Practice day: eight exercises
24. Quiz and answers
25. When something goes wrong
26. Cheat sheets
27. Checklist and what is next

## 1. Welcome to Nile Rentals

### What Frappe Rental does

Frappe Rental helps a business lend things out and keep track of them: who has what, until when, and what they owe. It replaces the notebook, the spreadsheet and the memory of the person at the counter.

#### A rental in five moments

| Moment | What happens | Where in the app |
|---|---|---|
| 1. Ask | The customer asks if something is free | Availability |
| 2. Reserve | You hold it for them, then confirm | Bookings |
| 3. Give | They collect it and you note its condition | Handovers |
| 4. Take back | They bring it back, you check it | Handovers |
| 5. Bill | An invoice and a payment close the story | Booking page |

> **Tip.** You will do all five moments yourself before the end of this handout.

### Who this handout is for

Level 1 is for the person who has never used the app. You do not need to know computers well; you need to know how to use a web page and a mouse or a finger.

**The four levels**

| Level | For | You can afterwards |
|---|---|---|
| 1 Beginner | Never used the app | Serve a customer from question to invoice |
| 2 Everyday | Counter and office staff | Run a whole day, deposits, damage, reports |
| 3 Power | Managers | Settings, alerts, approvals, pricing rules, import |
| 4 Expert | Owners and administrators | Contracts, billing rules, accounting, API, roles, backups |

> **Good to know.** If you can already make a booking, skip to Level 2. This handout does not rush: every step has its own page.

### Meet the demo company

Every example uses **Nile Rentals**, a small business in Cairo that rents out cameras, projectors and flats. The names, prices and dates are made up, so you can copy every step on a practice site without any risk.

**Demo data: what Nile Rentals owns**

| Item | Units | Price |
|---|---|---|
| Canon R6 camera kit | CAM-01, CAM-02, CAM-03 | EGP 600 per day |
| Epson projector | PRJ-01, PRJ-02 | EGP 250 per day |
| 2-bedroom apartment, Maadi | Apt 4B, Apt 5A | EGP 16,000 per month |

**Demo data: the customers**

| Customer | Who they are | Usually rents |
|---|---|---|
| Sara Mahmoud | Wedding photographer | Projectors |
| Nile Studios | Small film studio | Camera kits |
| Omar Khaled | Event organiser | Camera kits |
| Mona Adel | Teacher | Projectors |

### How to use this handout

- One chapter is one job, and every step of the job has its own page with a picture.
- Do the step on the practice site while you read it. Reading alone is not enough.
- Names in **bold** are buttons and screens exactly as written in the app.
- Pictures always show the English screens, even in the Arabic handout. The Arabic text explains each one.
- Numbered circles on a picture match the numbered steps beside it.
- Technical words such as Booking, Unit and Rate card stay in English in the Arabic version, as in the app, so you can match text and screen.

#### The coloured boxes

> **Tip.** Blue: a shortcut or a good habit.

> **Careful.** Amber: something that can cause trouble if you ignore it.

> **Check yourself.** Green: a question for you. Stop and try before you turn the page.

> **Worked example**
> - Dark blue: a worked example with real numbers from the demo company.


## 2. Words you will meet

### Things you rent

Learn these four words first. Everything else builds on them.

- **Item type**: A family of items that behave the same way, such as Device or Apartment.
- **Rental item**: A thing or service you rent out, such as the Canon R6 camera kit.
- **Unit**: One real copy of an item: CAM-01 is a unit of the camera kit.
- **Rate card**: The price list: how much per day, per week or per month.

> **Worked example**
> - A photo shop has the type **Device**. It lists the item **Canon R6 camera kit** at EGP 600 per day (rate card). On the shelf stand three real kits, the units **CAM-01, CAM-02, CAM-03**.

### People and promises

- **Customer**: The person or company that rents from you.
- **Booking**: A promise that a customer gets an item for certain dates.
- **Hold**: A short reservation that keeps the item free while the customer decides.
- **Confirmed**: The booking is final. The dates are blocked for everyone else.

**The life of a booking**

| Status | Meaning |
|---|---|
| Draft | A note, nothing reserved |
| Hold | Reserved for a short time |
| Confirmed | Final, dates locked |
| Returned | Item came back |

### Money words

- **Deposit**: Money kept as a guarantee and given back when the item returns safely.
- **Invoice**: The bill for the rental.
- **Total**: Price of all lines plus taxes, in the booking currency (EGP).
- **Sales Order**: The record behind a confirmed booking in the accounting side (ERPNext).

> **Good to know.** You never need to open the accounting side to do Level 1. Staff who handle money learn it in Level 2.

### Screen words

- **Availability**: Whether a unit is free on given dates, and the screen that tells you.
- **Calendar**: A picture of all bookings over days and weeks.
- **Handover**: The moment the customer takes the item, and later brings it back.
- **Sidebar**: The menu down the side with every screen.

- **Location**: The branch or place where items are kept.
- **Status**: Where a booking is now: Draft, Hold, Confirmed, Returned.
- **Activity**: The list on a booking that says who did what and when.
- **Dashboard**: The first screen: today at a glance.

> **Good to know.** Arabic readers: the pictures and a few menu names stay in English. This handout writes them exactly as you see them and explains them in Arabic.


## 3. Sign in and look around

### Before you sign in

You need three things: the web address of your rental site, a user name, and a password. Your manager gives you all three.

**Checklist before you start**

| I have | Example |
|---|---|
| The site address | https://rent.nile-rentals.example |
| My user name | nadia@nile-rentals.example |
| My password | Given by the manager, change it after the first sign-in |
| A modern browser | Chrome, Edge, Firefox or Safari |

> **Careful.** Never share your password. Every action is recorded under your name.

> **Tip.** Save the address as a bookmark so you can open it with one click.

### Step 1: Sign in

1. **Open the address** Type it in the browser bar and press Enter. The sign-in page appears.
2. **Type your user name and password** Click the first box, type the user name, then the password. Letters are case sensitive.
3. **Press Login** You arrive on the Bookings list or the Dashboard, depending on your site.

**If it does not work**

| You see | Do |
|---|---|
| Invalid login | Check caps lock and spelling, then try again |
| Account disabled | Ask the manager |
| Page does not load | Check the internet, then the address |

> **Check yourself.** Can you reach a screen with a menu at the side? Then you are in.

### Step 2: The Dashboard

Open **Dashboard** in the sidebar. It answers one question: what is happening today?

![The Dashboard: four tiles and four boxes.](figures/dashboard.en.png)

*The Dashboard: four tiles and four boxes.*

The page has two layers: four number tiles on top, and four boxes with lists below.

### Step 3: The four tiles

![The four tiles count today's work.](figures/dash-tiles.en.png)

*The four tiles count today's work.*

| Tile | It counts | Good value |
|---|---|---|
| Active bookings | Confirmed bookings that are running or coming | Any |
| Checked out | Items that are with customers now | Any |
| Overdue | Returns that are late | 0 |
| Revenue this month | Money billed this month | Growing |

> **Check yourself.** On a fresh Nile Rentals site the first tile shows 3. Why not 5? Because two of the five demo bookings are only on Hold.

### Step 4: The four boxes

![The four boxes list the actual bookings.](figures/dash-boxes.en.png)

*The four boxes list the actual bookings.*

1. **Arrivals today** Bookings that start today: get these items ready.
2. **Departures today** Bookings that end today: expect these items back.
3. **In use** Items with customers right now.
4. **Overdue returns** Items that should be back but are not. Call these customers first.

> **Tip.** "Nothing here" is good news, not an error.

### Step 5: Customise the page

![Customise lets you hide boxes.](figures/dash-customise.en.png)

*Customise lets you hide boxes.*

1. **Press Customise** The button is at the top right of the Dashboard.
2. **Drag or hide boxes** Keep what you need each morning, hide the rest.
3. **Save** Your choice is kept for your user only; colleagues keep theirs.

> **Check yourself.** Hide one box and bring it back. Did the page remember your choice after a refresh?


## 4. Find your way around

### The map of the app

Every screen is one click away in the **sidebar**. The page you are on is highlighted in white.

![The top of the sidebar.](figures/side-top.en.png)

*The top of the sidebar.*

**The screens you will use most**

| Sidebar name | Use it to |
|---|---|
| Dashboard | See today at a glance |
| Getting started | Follow the setup steps |
| Bookings | Create and find bookings |
| Calendar | See all dates together |
| Availability | Find what is free |
| Handovers | Give out and take back |

### Scroll to the rest

The sidebar is longer than the screen. Scroll inside it to see Catalog and Setup. **Help** and **Settings** are at the very bottom.

![Help and Settings sit at the bottom of the sidebar.](figures/side-bottom.en.png)

*Help and Settings sit at the bottom of the sidebar.*

**Sidebar groups**

| Group | What is in it |
|---|---|
| Top (no title) | Daily work: bookings, calendar, handovers |
| Catalog | What you rent and who rents: Items, Units, Customers |
| Setup | Prices, reports, rules, Help, Settings |

### The top bar and the trail

At the top of each page a trail such as **Rental / Bookings** tells you where you are. Click the first word to go up one level.

![The trail at the top shows where you are.](figures/trail.en.png)

*The trail at the top shows where you are.*

- The **right side** of the bar holds the buttons of the page, such as **Create** or **New**.
- On a booking, the trail shows the booking number and its status badge.

### Search, filter, sort

Every list has the same tools at the top: a search box, filters and a sort. Learn them once and use them everywhere.

![Search, filters and sort on every list.](figures/book-filters.en.png)

*Search, filters and sort on every list.*

1. **Search** Type a booking number or a customer name.
2. **Filter** Choose a Status, Type, Location or dates.
3. **Sort and group** Sort by created date, group by status.

> **Tip.** Filters stay until you clear them. If a list looks empty, check the filters first.

### Practice: find five things

| Find this | Where | Answer in the demo |
|---|---|---|
| The booking of Mona Adel | Bookings, search box | Epson projector, Hold |
| How many units exist | Units | 7 |
| The projector rate | Rate cards | EGP 250 / day |
| What is in use now | Dashboard | Nothing yet |
| The Help page | Bottom of the sidebar | Help |

> **Check yourself.** Time yourself: all five in under three minutes means you know the map.


## 5. Getting started: the setup checklist

### The checklist screen

A new site starts with **Getting started**. It lists what to set up and ticks each step when you finish it. Crossed-out lines are done.

![Getting started ticks off the setup steps.](figures/getting-started.en.png)

*Getting started ticks off the setup steps.*

### The seven steps

| # | Step | Why | Chapter |
|---|---|---|---|
| 1 | Create a Rental Type | Groups items that behave alike | 6 |
| 2 | Create a Rate Card | The price list | 10 |
| 3 | Create a Rental Item | What you rent | 7 |
| 4 | Add Rental Units | The real copies | 8 |
| 5 | Create your first Booking | The goal | 12 |
| 6 | Set up a Staff Alert | Level 3 | - |
| 7 | Create a Contract | Level 4 | - |

> **Good to know.** Steps 6 and 7 are for managers. A beginner can leave them unticked.

### Quick start by business type

![Quick start installs ready-made types and a sample item.](figures/gs-quick.en.png)

*Quick start installs ready-made types and a sample item.*

Below the list, **Quick start by business type** installs matching types and one sample item for you. The chips say things like Equipment and tools, Apartments, rooms and spaces, Car rental or Photo and video studio.

> **Tip.** It is safe to press twice. It never duplicates what exists.

### Which chip for Nile Rentals?

| Nile Rentals rents | Chip to press |
|---|---|
| Cameras and projectors | Equipment and tools |
| A flat in Maadi | Apartments, rooms and spaces |

Press both chips once. Then open **Items**: the sample items appear next to the ones you add yourself.

> **Careful.** Sample items are real records. Delete the ones you do not need so customers do not see them.

### Check yourself

> **Check yourself.** Open Getting started on the practice site. How many steps are crossed out? Five of seven on the demo site: type, rate card, item, units and first booking.

> **Check yourself.** Which two steps does a beginner leave for the manager? Staff Alert and Contract.

> **Good to know.** You can return to this page at any time to see what is still missing on a new site.


## 6. Item, unit and type

### Three layers

Think of a camera shop. The **type** is "Device". The **item** is "Canon R6 camera kit", the model you advertise. The **units** are the three kits on the shelf. A customer books the item; the app picks a free unit.

**Demo data: the three layers**

| Type | Item | Units |
|---|---|---|
| Device | Canon R6 camera kit | CAM-01, CAM-02, CAM-03 |
| Device | Epson projector | PRJ-01, PRJ-02 |
| Apartment | 2-bedroom apartment, Maadi | Apt 4B, Apt 5A |

> **Good to know.** The same idea fits a car rental (type Car, item Toyota Corolla, units plates), a hall (type Space, item Main hall, one unit) or a service.

### Why three layers?

| Layer | Answers the question | Who changes it |
|---|---|---|
| Type | How does this kind of thing behave? | Manager, rarely |
| Item | What do we advertise and at what price? | Staff, sometimes |
| Unit | Which physical copy is where? | Staff, daily |

- Customers choose items, never units, so you can swap a broken kit for another without telling anyone.
- The price lives on the item, so all three kits cost the same.
- Damage and service are tracked per unit, so you know which kit needs repair.

### Look at the Items list

Open **Items** in the sidebar. Each row is one item: its name, its type, where it is kept, its rate card and whether it is published on the website.

![The Items list.](figures/items-list.en.png)

*The Items list.*

### Look at the Units list

Open **Units**. Each row is one real copy with its item, its status and its location.

![The Units list.](figures/units-list.en.png)

*The Units list.*

> **Tip.** A unit with status Available can be booked. Other statuses mean it is in repair or blocked.

### Check yourself

> **Check yourself.** How many units does the Epson projector have? Two. If a customer books it for Friday, can another customer book it for Friday too? Yes, once, because the second unit is free.

> **Check yourself.** Name the type, the item and two units of the flat. Apartment; 2-bedroom apartment, Maadi; Apt 4B and Apt 5A.


## 7. Add a rental item

### The plan

We will add a **Sony A7 IV camera kit** to Nile Rentals. You need three things: a name, a type and a rate card.

**Demo data: what we will enter**

| Field | Value |
|---|---|
| Name | Sony A7 IV camera kit |
| Item type | Device |
| Location | Nile Rentals, Cairo |
| Rate card | Camera kit daily (EGP 600 per day) |
| Show on website | Tick |

> **Careful.** Practise on the practice site. Do not add practice items to a live business.

### Step 1: Open Items, press New

1. **Open Items** Click **Items** in the sidebar under Catalog.
2. **Press New** The button is at the top right.

![Press New on the Items list.](figures/items-new-btn.en.png)

*Press New on the Items list.*

> **Check yourself.** Does a form called New Item open? If not, check that you are on Items, not Units.

### Step 2: Name and type

![Name and Item type.](figures/items-new-fields.en.png)

*Name and Item type.*

1. **Name** Type `Sony A7 IV camera kit`. Use the name customers know.
2. **Item type** Choose `Device` from the list. This field is required (star).

> **Tip.** A clear name helps: "Sony A7 IV camera kit" beats "Camera 2".

### Step 3: Location and price

![Location and Rate card.](figures/items-new-price.en.png)

*Location and Rate card.*

1. **Location** Choose `Nile Rentals, Cairo`: where the kits are kept.
2. **Rate card** Choose `Camera kit daily`. The price now comes from it.
3. **Capacity (people)** Leave empty for equipment. It is for rooms and halls.

### Step 4: Show on website, save

![Show on website and Save.](figures/items-new-save.en.png)

*Show on website and Save.*

1. **Show on website** Tick it if customers may book this item online. Leave it off for in-person only.
2. **Save** The button is grey until every starred field is filled. Press it once.

> **Careful.** Do not press Save twice. If nothing seems to happen, wait three seconds and look at the list.

### What you should see

- The item opens as a saved record with its name at the top.
- It appears in the **Items** list.
- It cannot be booked yet: it has no units. That is the next chapter.

**Common mistakes**

| Mistake | Result | Fix |
|---|---|---|
| Wrong item type | Booking form offers the item under another type | Open the item, change the type |
| No rate card | The booking price is zero | Choose a rate card |
| Typing a new name for the same item | Two items for one thing | Search Items first |

### Check yourself

> **Check yourself.** Where does the price of the new item come from? From its rate card.

> **Check yourself.** Can customers book the Sony kit now? Not yet: it has no units.

> **Worked example**
> - **Try it again.** Add an item called **Aputure light kit**: type Device, rate card Camera kit daily, location Nile Rentals, Cairo. Do not tick Show on website.


## 8. Add units

### Why units matter

An item with no units cannot be booked, because there is nothing to hand over. Each unit gets its own name so staff know which kit left the shop.

**Demo data: units to add**

| Unit name | Item | Location |
|---|---|---|
| CAM-04 | Sony A7 IV camera kit | Nile Rentals, Cairo |
| CAM-05 | Sony A7 IV camera kit | Nile Rentals, Cairo |

> **Tip.** Use a short name that is also written on the item, for example on a sticker. Then handover takes seconds.

### Step 1: Open Units, press New

![Press New on the Units list.](figures/units-new-btn.en.png)

*Press New on the Units list.*

1. **Open Units** It is under Catalog in the sidebar.
2. **Press New** A blank form called New Unit opens.

### Step 2: Name and item

![Name, Item and Location of a unit.](figures/units-new-fields.en.png)

*Name, Item and Location of a unit.*

1. **Name** Type `CAM-04`.
2. **Item** Start typing `Sony` and choose the Sony A7 IV kit from the list.
3. **Location** Choose `Nile Rentals, Cairo`.

### Step 3: The other fields

| Field | Fill it when | Example |
|---|---|---|
| Status | Normally leave as is (Available) | Available |
| Barcode | It is created for you | RU-00008 |
| NFC tag | Only if you use NFC stickers | - |
| Serial No | Only for items with a serial number | - |
| Quantity (pooled) | For things counted not named, like chairs | - |

> **Good to know.** A pooled unit stands for many identical things: one line "Folding chair" with quantity 200.

### Step 4: Save and repeat

1. **Press Save** The unit is created and the barcode appears.
2. **Go back and press New again** Create `CAM-05` the same way.

![The Units list.](figures/units-list.en.png)

*The Units list.*

> **Check yourself.** Open Units. Do you see CAM-04 and CAM-05 with the status Available?

### Prove it works

Now the Sony kit has two units, so it can be booked twice on the same day. Check it in **Availability** (chapter 11).

**Common mistakes**

| Mistake | Fix |
|---|---|
| Unit linked to the wrong item | Open the unit, change Item |
| Same name twice | Rename one, for example CAM-04B |
| Unit left in a repair status | Set the status back to Available |


## 9. Add a customer

### Customers come first

Before you can book, the customer must exist. The **Customers** list shows everyone you have rented to.

![The Customers list.](figures/cust-list.en.png)

*The Customers list.*

### Step 1: Search before you add

Two records for one person cause confusion: split history, two invoices, wrong totals. Always search first.

![Search before you add.](figures/cust-search.en.png)

*Search before you add.*

1. **Type part of the name** Three letters are enough: `san` finds Sandra, Hassan, Nile Studios.
2. **Look at the results** Same name but another phone? Ask the customer before you decide.

### Step 2: Press New

![The New Customer form.](figures/cust-new-fields.en.png)

*The New Customer form.*

1. **Name** Type the full name, for example `Hana Samir`.
2. **Type** Individual for a person, Company for a business.
3. **Group and Territory** Keep the defaults unless your manager told you otherwise.

### Step 3: Save and check

1. **Save** Press Save once.
2. **Find the customer in the list** Search `Hana`. She appears with the type Individual.

**Demo data: customers to practise with**

| Name | Type | Good for practising |
|---|---|---|
| Sara Mahmoud | Individual | A hold, then a confirmation |
| Nile Studios | Company | A multi-day camera booking |
| Omar Khaled | Individual | A handover today |
| Mona Adel | Individual | A short projector hold |

### Customer details to keep clean

- Spell the name the way it is on the customer's ID if you may need a contract or an invoice.
- A company is one customer, even if five people call. Put the contact person in the notes.
- Never delete a customer who has bookings. Ask the manager.

> **Check yourself.** You find "Omar Khalid" in the list but the customer says "Omar Khaled". What do you do? Ask, then correct the spelling on the record rather than creating a second one.


## 10. Prices: rate cards

### Nobody types a price

You never type a price on a booking. The app reads it from the item's **rate card**. That keeps prices equal for every customer and every staff member.

![Rate cards hold the prices.](figures/rates.en.png)

*Rate cards hold the prices.*

### Reading a rate card

**Demo data: Nile Rentals rate cards**

| Rate card | Per | Rate (EGP) |
|---|---|---|
| Camera kit daily | Day | 600 |
| Projector daily | Day | 250 |
| Apartment monthly | Month | 16,000 |

A rate card can hold several time units: hour, day, week, month. The app picks the cheapest fair combination for the dates chosen.

### Worked example: three days of camera

> **Worked example**
> - Nile Studios rents the Canon R6 kit for 3 days.
> - 3 days × EGP 600 = **EGP 1,800**
> - Taxes: 0 in the demo. Total on the booking: **EGP 1,800**.

**Try these**

| Rent | Days | Total (EGP) |
|---|---|---|
| Canon R6 kit | 1 | 600 |
| Canon R6 kit | 4 | 2,400 |
| Epson projector | 2 | 500 |
| Epson projector | 5 | 1,250 |

> **Check yourself.** What does Epson for 5 days cost? 5 × 250 = EGP 1,250.

### Who changes prices

> **Good to know.** Only a manager changes rate cards. If a price looks wrong, tell your manager instead of fixing it on the booking.

**A price looks wrong: check this first**

| Check | Why |
|---|---|
| Number of days | 10:00 to 10:00 two days later is 2 days |
| Item and rate card | A wrong card gives a wrong price |
| Quantity | Two units cost twice |

### Check yourself

> **Check yourself.** Where is the price of the Sony kit stored? On its item, through the rate card.

> **Check yourself.** A booking shows EGP 0. Name two likely causes. No rate card on the item, or the dates give zero days.


## 11. Check what is free

### The phone call

A customer phones: "Do you have a camera next weekend?" Do not guess and do not look at paper. Open **Availability**, enter the dates and press **Search**.

![Availability finds what is free for your dates.](figures/avail.en.png)

*Availability finds what is free for your dates.*

### Step 1: The dates

![From and To.](figures/avail-dates.en.png)

*From and To.*

1. **From** Pick the start date and time.
2. **To** Pick the end date and time. 09:00 to 09:00 is exactly one day.

> **Careful.** Time matters. 09:00 to 18:00 on the same day is a part of a day and may be priced as one day.

### Step 2: Narrow it down

![Type, Location and Qty narrow the search.](figures/avail-filters.en.png)

*Type, Location and Qty narrow the search.*

| Field | Use it to |
|---|---|
| Type | Only Devices, or only Apartments |
| Location | Only one branch |
| Qty | The customer needs 2 kits, not 1 |

### Step 3: Search and read

![Free units with their price.](figures/avail-results.en.png)

*Free units with their price.*

Free units appear with their price for exactly those dates. Nothing listed means nothing free.

> **Tip.** Press **Search** again after you change a date. The list does not update by itself.

### Worked example

> **Worked example**
> - Question: two camera kits for Friday 10:00 to Sunday 10:00?
> - Fill From and To, Qty 2, Search.
> - Result: three units free, because the only camera booking is for Nile Studios on other days.
> - Price for 2 days × 2 kits × EGP 600 = **EGP 2,400**.

> **Check yourself.** Search the camera kit for the next 14 days. Are CAM-01 to CAM-03 all free? At least two are free on any day.

### When nothing is free

**What to offer**

| Situation | Say |
|---|---|
| Free a day earlier or later | "We have one on Thursday, will that work?" |
| Another item of the same type | "The Sony kit is free." |
| Nothing at all | Offer a hold on the first free date, or say no honestly. |

> **Good to know.** Honest answers keep customers. Never promise a unit you have not seen as free in Availability.


## 12. Make your first booking

### The job

Sara Mahmoud wants the Epson projector for two days starting in two weeks. This is the most important job in the app, so we take it slowly, one page per step.

**Demo data: the booking we will make**

| Field | Value |
|---|---|
| Customer | Sara Mahmoud |
| Item type | Device |
| Item | Epson projector |
| From | In 14 days, 10:00 |
| To | In 16 days, 10:00 |
| Expected price | 2 × 250 = EGP 500 |

### Step 1: Open the form

![Press Create to open the New booking form.](figures/book-create-btn.en.png)

*Press Create to open the New booking form.*

1. **Open Bookings** The list of all bookings appears.
2. **Press Create** The New booking form opens. Its buttons are Save draft and Save and hold.

### Step 2: The customer

![Choose the customer.](figures/book-new-customer.en.png)

*Choose the customer.*

1. **Click Customer** A search box opens.
2. **Type `Sara`** Matching customers appear below.
3. **Pick Sara Mahmoud** Click the name. It fills the box.

### Step 3: Item type and dates

![Item type and dates.](figures/book-new-dates.en.png)

*Item type and dates.*

1. **Item type** Choose `Device`.
2. **From** Date two weeks ahead, 10:00.
3. **To** Two days later, 10:00.

### Step 4: The item

![Choose the item; leave Unit empty.](figures/book-new-item.en.png)

*Choose the item; leave Unit empty.*

1. **Under Items, click Item** Type `Epson` and pick Epson projector.
2. **Leave Unit empty** The app chooses a free unit for you.
3. **Quantity 1** One projector.

> **Tip.** Press **Add item** to put more on the same booking: a camera and a projector together.

### Step 5: Check the price

![The price appears on the right.](figures/book-new-price.en.png)

*The price appears on the right.*

The **Price** panel on the right updates as you type. It shows days × rate and the total in EGP.

> **Check yourself.** Does it say 2 × Day 250 = 500? If not, check the dates.

### Step 6: Save and hold

![A booking filled in: the price appears on the right.](figures/book-new-filled.en.png)

*A booking filled in: the price appears on the right.*

| Button | Does |
|---|---|
| Save draft | Keeps the booking private to you. Nothing is reserved. |
| Save and hold | Reserves the unit for a short time. |

Press **Save and hold**. The booking page opens with the status Hold.

### What you should see

- A booking number such as RB-2026-00011 and an orange **Hold** badge.
- A line "Hold expires" with a time a few hours ahead.
- EGP 500 in the Summary.
- A bar on the **Calendar** in orange.

> **Careful.** If the booking page shows an error in red, read it. Most are plain: "No unit is free for these dates."

### Check yourself

> **Check yourself.** What is the difference between Save draft and Save and hold? A draft reserves nothing; a hold reserves the unit.

> **Worked example**
> - **Try it again.** Book the Canon R6 kit for **Omar Khaled**, 3 days starting next Monday 10:00. Expected price: 3 × 600 = **EGP 1,800**.


## 13. Hold, confirm, release

### The four statuses

A booking moves through a few statuses. Learn these four and you understand the whole system.

**Booking statuses**

| Status | Meaning | Colour | You can |
|---|---|---|---|
| Draft | Only a note. Nothing is reserved. | Grey | Edit freely |
| Hold | Reserved for a short time. | Orange | Confirm or release |
| Confirmed | Final. A Sales Order is created. | Blue | Hand over, invoice |
| Returned | The item came back. | Green | Review, close |

### Open a booking on hold

![A booking on hold.](figures/bd-hold.en.png)

*A booking on hold.*

1. **Open Bookings** Find the booking for Mona Adel (Epson projector).
2. **Click it** The page shows the orange Hold badge and a line **Hold expires** with a time.

### Confirm when the customer agrees

![Confirm turns a hold into a final booking.](figures/bd-confirm.en.png)

*Confirm turns a hold into a final booking.*

1. **Ask the customer** Dates, item and price are right? A yes is a yes.
2. **Press Confirm** The black button at the top right.
3. **Look at the badge** It turns blue: Confirmed. The dates are locked for others.

### Release when the customer says no

![Release hold frees the unit.](figures/bd-release.en.png)

*Release hold frees the unit.*

Press **Release hold**. The unit is free again at once and shows free in Availability and on the Calendar.

> **Careful.** A hold that nobody confirms runs out by itself. Do not rely on a hold to keep a unit for days.

### Worked example

> **Worked example**
> - Mona Adel holds the projector for Dec 10 to 11.
> - She phones back at 13:00: "Yes, I will take it." You confirm. Status: Confirmed.
> - If she had not called, the hold would have run out and the unit would be free for the next customer.

**What each button changes**

| Button | Before | After |
|---|---|---|
| Confirm | Hold | Confirmed |
| Release hold | Hold | Released (free) |
| Cancel | Confirmed | Cancelled |

### Check yourself

> **Check yourself.** Which button turns a hold into a final booking? Confirm.

> **Check yourself.** What colour is a Hold on the Calendar? Orange. And Confirmed? Blue.

> **Check yourself.** A customer asks you to keep a unit "until Friday" without paying. What do you say? A hold lasts only a few hours; confirm the booking to keep it.


## 14. Read a booking page

### One page, everything

Click any booking in the list to open its page. Everything about the booking lives here, and nothing needs to be copied to another screen.

![A confirmed booking.](figures/bd-full.en.png)

*A confirmed booking.*

### The top buttons

![The buttons at the top of a booking.](figures/bd-top.en.png)

*The buttons at the top of a booking.*

| Button | What it does |
|---|---|
| Print | Makes a printable page of the booking |
| Book again | Copies the booking for new dates |
| Save as template | Keeps a booking as a model for later |
| Cancel / Release hold | Stops the booking |
| Create invoice / Confirm | The next step in the life of the booking |

### The tabs

![The tabs of a booking.](figures/bd-tabs.en.png)

*The tabs of a booking.*

| Tab | Shows |
|---|---|
| Overview | Customer, dates, location, source |
| Items | The units on this booking |
| Billing | Invoices of the booking |
| Deposit & damage | Guarantee money and damage reports |
| Messages, Files, Documents | Notes, photos, signed papers |
| Handover | Check-out and return records |

### The summary column

![Summary, Deposit, Linked and Activity.](figures/bd-summary.en.png)

*Summary, Deposit, Linked and Activity.*

- **Summary:** net, taxes and total in EGP.
- **Deposit:** what is required and what is held.
- **Linked:** the Sales Order that exists once the booking is confirmed.
- **Activity:** who did what and when.

### The items table

Under the form a small table lists each line: item, unit, quantity, basis, rate and amount.

**Demo data: the booking of Omar Khaled**

| Item | Unit | Qty | Basis | Rate | Amount |
|---|---|---|---|---|---|
| Canon R6 camera kit | CAM-01 | 1 | 2 × Day | 600 | 1,200 |

> **Tip.** The unit is chosen by the app. If a customer needs a specific one, open the line and change it.

### The Activity log

Activity is your memory. It lists every change in order, newest first: created, held, confirmed, with the time.

**Reading Activity**

| Line | Means |
|---|---|
| Booking created | Someone opened it |
| Status set to Hold | The unit was reserved |
| Status set to Confirmed | The customer agreed |

> **Good to know.** When a customer says "I never confirmed that", Activity shows who did it and when.

### Check yourself

> **Check yourself.** Open the booking of Omar Khaled. Who is the customer, which unit and what is the total? Omar Khaled, a camera kit unit, EGP 1,200 for 2 days.

> **Check yourself.** Which button helps a returning customer fastest? Book again.


## 15. See it all on the Calendar

### A picture of the shop

The **Calendar** puts every unit on its own row and every day in a column. A coloured bar is a booking. Empty space is free.

![The Calendar shows every unit and every booking.](figures/cal.en.png)

*The Calendar shows every unit and every booking.*

### Step 1: Choose the view

![Week, 2 weeks, Month and Today.](figures/cal-views.en.png)

*Week, 2 weeks, Month and Today.*

| View | Best for |
|---|---|
| Week | Today and the next days, in detail |
| 2 weeks | Planning the next fortnight |
| Month | Seeing busy and quiet periods |

> **Tip.** **Today** jumps back to now. The arrows move one period.

### Step 2: Read the colours

![The colours: Draft, Hold, Confirmed, Returned, Blocked.](figures/cal-legend.en.png)

*The colours: Draft, Hold, Confirmed, Returned, Blocked.*

| Colour | Status | What to do |
|---|---|---|
| Grey | Draft | Decide |
| Orange | Hold | Chase for a decision |
| Blue | Confirmed | Prepare the item |
| Green | Returned | Nothing |
| Red | Blocked | Not for rent: repair or reserved for own use |

### Step 3: Book from the calendar

![New booking from the calendar.](figures/cal-new.en.png)

*New booking from the calendar.*

1. **Drag across empty days** Click an empty cell on the row of a unit and drag to the last day.
2. **Or press New booking** It opens the same form you learned in chapter 12.

> **Check yourself.** Drag across three free days on CAM-02. Which form opens, and are the dates filled in? The New booking form, with the dates already filled.

### Step 4: Filter the rows

![Location, Type and Group by location.](figures/cal-filters.en.png)

*Location, Type and Group by location.*

- **Location** shows one branch.
- **Type** shows only Devices or only Apartments.
- **Group by location** puts units of each branch together.

### Move a booking, carefully

> **Careful.** Dragging an existing bar moves that booking to other days. Make sure you meant it before you let go.

> **Worked example**
> - Omar Khaled phones: "Can I come Tuesday instead of Monday?"
> - Check Availability for Tuesday first. If free, drag the bar one day to the right.
> - Open the booking and read Activity: the change is recorded.


## 16. Hand the item over

### The Handovers screen

When the customer arrives, open **Handovers**. The left column lists bookings **to hand out**; the right column lists those **to take back**.

![Handovers: hand out and take back.](figures/hand.en.png)

*Handovers: hand out and take back.*

### Step 1: Find the booking

![Find a booking by number or barcode.](figures/hand-find.en.png)

*Find a booking by number or barcode.*

1. **Look in To hand out** Click the booking number in the list.
2. **Or scan** Type the booking number or scan a barcode in the box at the top and press **Find**.

### Step 2: Check with the customer

Look at the item together before it leaves. Anything already scratched or missing is written down now, not later.

**Handover check for a camera kit**

| Look at | OK? |
|---|---|
| Body and lens: scratches | ☐ |
| Battery and charger | ☐ |
| Memory card | ☐ |
| Bag and straps | ☐ |

> **Tip.** A photo of the item on the booking (Files tab) settles most disputes later.

### Step 3: Complete the checkout

1. **Press the check-out action** The booking moves to **Checked out**.
2. **Give the item and the paper** Print the booking if the customer wants a copy.

> **Check yourself.** Look at the Dashboard: does the Checked out tile now show 1 more? Yes. The item also appears in the In use box.

### Working offline

Handovers keep working when the connection drops. Changes wait on your device and are sent when the internet returns.

> **Good to know.** A banner at the top says when changes are waiting. Do not close the browser until it says they were sent.

### Worked example

> **Worked example**
> - Omar Khaled comes at 10:15 for the Canon R6 kit booked for today.
> - You open Handovers and click his booking. Unit CAM-01. You check body, lens, battery, card, bag together.
> - One scratch on the lens hood is noted. You complete the checkout. Time: three minutes.


## 17. Take it back

### The same screen, the other column

Returns use **Handovers** too. Look in the right-hand column, **To take back**.

![The To take back column.](figures/hand-back.en.png)

*The To take back column.*

> **Good to know.** A late return also appears on the Dashboard under **Overdue returns**.

### Step 1: Open the booking

1. **Click the booking in To take back** Or scan its barcode.
2. **Compare with the handover notes** The scratch on the lens hood was already there. Is anything new?

### Step 2: Check the item

**Return check**

| Look at | Compare with |
|---|---|
| Everything from the list is back | Handover checklist |
| No new scratch or crack | Handover notes and photos |
| The item works | Switch it on |

> **Tip.** Never rush a return because there is a queue. A missed damage costs more than a minute.

### Step 3: Report damage if any

1. **Choose the damage option** Describe what is wrong in plain words.
2. **Add a photo** Use the Files tab of the booking.
3. **Block the unit if needed** A blocked unit cannot be rented until repaired.

> **Careful.** Do not decide the charge yourself. Your manager decides what the customer pays for damage.

### Step 4: Finish the return

Press the return action. The booking turns green (Returned). The deposit can now be given back, unless damage is reported.

> **Worked example**
> - Nile Studios returns CAM-02 one day late.
> - Booked 3 days at EGP 600 = EGP 1,800. The extra day is a new charge: your manager decides.
> - Write the lateness in the booking messages so the next person sees it.

### Check yourself

> **Check yourself.** Where does a late return appear on the Dashboard? Under Overdue returns, and the Overdue tile counts it.

> **Check yourself.** Who decides the damage charge? The manager.


## 18. Deposit, invoice and payment

### Where money lives

Money lives on the booking page. The **Summary** shows the total, **Deposit** shows what was asked and held, and **Create invoice** makes the bill.

![Summary, Deposit, Linked and Activity.](figures/bd-summary.en.png)

*Summary, Deposit, Linked and Activity.*

### Step 1: The deposit box

| Line | Means |
|---|---|
| Required | What the customer must leave |
| Held | Not needed, or the amount you keep now |

> **Good to know.** Some items need a deposit (a camera kit may need EGP 3,000), others do not. The item decides.

### Step 2: Collect the deposit

![The Deposit & damage tab.](figures/bd-deposit-tab.en.png)

*The Deposit & damage tab.*

1. **Open Deposit & damage** It is a tab on the booking page.
2. **Request and collect** Write the amount and the way it was paid.
3. **Release later** When the item is back safely, release it to the customer.

### Step 3: Create the invoice

![Create invoice makes the bill.](figures/bd-invoice-btn.en.png)

*Create invoice makes the bill.*

1. **Press Create invoice** It builds the bill from the booking lines.
2. **Open the Billing tab** The invoice is listed with its status.

> **Careful.** Making an invoice twice does not bill twice: the app sees that one exists. Still, ask before you press a button you do not know.

### Step 4: Record the payment

When the customer pays, the payment is recorded against the invoice and the booking shows it as paid. Level 2 shows partial payments, payment plans and refunds.

**Demo data: what Omar Khaled owes**

| Line | Amount (EGP) |
|---|---|
| Canon R6 camera kit, 2 days × 600 | 1,200 |
| Taxes | 0 |
| **Total** | **1,200** |

### Worked example, start to end

> **Worked example**
> - Day 1: Omar books the camera for 2 days: EGP 1,200. Deposit EGP 3,000 collected.
> - Day 3: camera back, no damage. Deposit released: EGP 3,000 back.
> - Same day: invoice created for EGP 1,200 and paid.

> **Check yourself.** How much does Omar pay in total, and how much does he get back? He pays EGP 1,200 for the rental and gets EGP 3,000 deposit back.

### Check yourself

> **Check yourself.** Where do you find the invoice of a booking? In the Billing tab.

> **Check yourself.** What is the deposit for? To guard against damage or loss; it is returned when the item is back safely.


## 19. Change or cancel a booking

### Three common cases

**What to do**

| The customer says | You do |
|---|---|
| "I do not want it any more" (on hold) | Press Release hold |
| "I do not want it any more" (confirmed) | Press Cancel and note the reason; a fee may apply |
| "Same thing next month" | Press Book again and choose new dates |

> **Tip.** Cancelling frees the unit at once. It appears free on the Calendar and in Availability.

### Release a hold

![Release hold frees the unit.](figures/bd-release.en.png)

*Release hold frees the unit.*

1. **Open the booking** From Bookings or from its bar on the Calendar.
2. **Read Activity** Make sure it is the right booking.
3. **Press Release hold** Confirm any question the app asks.

### Cancel a confirmed booking

![Cancel stops a confirmed booking.](figures/bd-cancel.en.png)

*Cancel stops a confirmed booking.*

> **Careful.** A cancellation after the free period may carry a fee under your rules. The app shows the amount before you confirm.

If the customer already paid, tell your manager. The refund is a Level 2 job.

### Book again

![The buttons at the top of a booking.](figures/bd-top.en.png)

*The buttons at the top of a booking.*

1. **Press Book again** A small panel asks for the new start and end.
2. **Press Create draft** A copy is made as a draft with the same customer and items.
3. **Save and hold, then confirm** As in chapter 12.

### Check yourself

> **Check yourself.** A customer cancels a confirmed camera booking two days before. Name the three things you do. Open the booking, press Cancel and note the reason, tell the manager if money was paid.

> **Check yourself.** How does the unit show on the Calendar afterwards? As empty space: free.


## 20. Your daily routine

### The Today board

The **Today board** has three columns: **Arriving today**, **In house** and **Departing today**. It is the page to leave open on the counter.

![The Today board.](figures/today.en.png)

*The Today board.*

### A ten-minute morning

**At Nile Rentals**

| Minute | Do this | Screen |
|---|---|---|
| 0 | Read the four tiles | Dashboard |
| 2 | Who arrives and leaves today? | Today board |
| 4 | Chase any Overdue returns | Dashboard |
| 6 | Confirm or release old holds | Bookings |
| 8 | Glance at the next 2 weeks | Calendar |

### Chase the holds

![Filter the Status to Hold.](figures/book-status-filter.en.png)

*Filter the Status to Hold.*

1. **Open Bookings** Filter Status to Hold.
2. **Phone the customers** Ask each: yes or no?
3. **Confirm or release** Leave no hold to run out by accident.

### Close of day

**Five minutes before closing**

| Check | Where |
|---|---|
| Everything due back today is back or phoned | Dashboard, Overdue returns |
| Tomorrow's arrivals are prepared | Today board |
| No hold left open that should be decided | Bookings |

> **Tip.** Write one line in the booking messages for anything unusual. Tomorrow's colleague will thank you.

### Check yourself

> **Check yourself.** Which column holds a booking that started yesterday and ends tomorrow? In house.

> **Check yourself.** Which Dashboard box do you read first when you arrive? Overdue returns, because those need a phone call.


## 21. Get help inside the app

### You are never alone

**Help** is near the bottom of the sidebar. It holds short guides in plain language.

![The Help page.](figures/help.en.png)

*The Help page.*

### Search the guides

![Search the guides.](figures/help-search.en.png)

*Search the guides.*

1. **Type a word** For example `deposit` in **Search help**. Articles filter as you type.
2. **Click a title** The text appears on the right. Articles are short on purpose.

### Replay the tour

![Replay the tour.](figures/help-tour.en.png)

*Replay the tour.*

Press **Replay the tour** at the top right to see the guided walk again, as often as you like.

### When the guides do not answer

Write down three facts and send them to your manager: the booking number, what you pressed, and what you expected. With those three facts most problems are solved in minutes.

**A good message**

| Fact | Example |
|---|---|
| Booking | Booking of Mona Adel, projector |
| I pressed | Confirm |
| I expected | The badge turns blue |


## 22. A look at Settings

### What Settings is

**Settings** is the last name in the sidebar. As a beginner you only need to know it exists. A manager uses it to decide who is alerted about what, and much more.

![Settings: who is alerted about what.](figures/settings.en.png)

*Settings: who is alerted about what.*

### Reading the notifications table

> **Good to know.** The table says, for example: when a **Damage reported** event happens, alert everyone with the role **Rental Manager** inside the app, and optionally by email.

| Column | Means |
|---|---|
| Event | What happened |
| Role | Who is told |
| In-app | A message inside the app |
| Email | Also by email |

### Look, do not touch

> **Careful.** Settings change what everybody sees. If you are not a manager, look but do not touch. Level 3 explains the options one by one.

> **Check yourself.** Can you say what the Email column does? It also sends the alert by email to that role.


## 23. Practice day: eight exercises

### The plan

Use a practice site, not your live business. Tick each exercise when it works. If something does not match, the chapter number tells you where to read again.

| # | Exercise | Expected result | Chapter |
|---|---|---|---|
| 1 | Open the Dashboard and read the Active bookings tile | 3 | 3 |
| 2 | Add the item Sony A7 IV camera kit | Appears in Items | 7 |
| 3 | Add units CAM-04 and CAM-05 | Both Available | 8 |
| 4 | Add the customer Hana Samir | Found by search | 9 |
| 5 | Search Availability for the Sony kit for 3 days | 2 units free | 11 |
| 6 | Book it for Hana for 2 days: Save and hold | EGP 1,200 | 12 |
| 7 | Confirm it and find the bar on the Calendar | Blue bar | 13 |
| 8 | Cancel it and see the unit free again | Bar gone | 19 |

### Exercises 1 to 4: setting up

> **Worked example**
> - **Exercise 2.** Items, New. Name Sony A7 IV camera kit, type Device, location Nile Rentals, Cairo, rate card Camera kit daily. Save.
> - **Exercise 3.** Units, New twice: CAM-04 and CAM-05, both on the Sony kit.
> - **Exercise 4.** Customers, search Hana, then New: Hana Samir, Individual.

> **Check yourself.** After exercise 3, how many units does Sony have? Two.

### Exercises 5 to 8: serving a customer

> **Worked example**
> - **Exercise 5.** Availability: From today 10:00, To in 3 days 10:00, Search. Two Sony units are free.
> - **Exercise 6.** Bookings, Create. Hana Samir, Device, Sony A7 IV, 2 days. Price 2 × 600 = **EGP 1,200**. Save and hold.
> - **Exercise 7.** Confirm. Open Calendar: a blue bar on a Sony unit.
> - **Exercise 8.** Cancel. The bar disappears.

### Stretch exercises

| # | Try | Hint |
|---|---|---|
| 9 | Book a camera and a projector together for Sara Mahmoud | Add item |
| 10 | Use Book again on the booking of Omar Khaled for next month | Top bar of the booking |
| 11 | Customise the Dashboard: hide one box | Customise |
| 12 | Search help for the word deposit | Help |

### Self-assessment

- [ ] I did all eight exercises without looking
- [ ] I understood every price shown
- [ ] I know why the Sony kit needs units
- [ ] I can explain the colours on the Calendar

> **Good to know.** Anything unticked: go back to the chapter named in the exercise table and read it once more, slowly.

### Worked answers

| Exercise | Answer |
|---|---|
| 1 | 3 active bookings on a fresh demo site |
| 5 | 2 units free of Sony |
| 6 | EGP 1,200: 2 days × 600 |
| 7 | Blue bar |
| 8 | The unit shows free again |


## 24. Quiz and answers

### Ten questions

Cover the next page and try all ten. Eight or more correct means you are ready for Level 2.

1. What is the difference between an item and a unit?
2. Where does the price of a booking come from?
3. What does a booking on Hold do to the unit?
4. Which button makes a hold permanent?
5. A customer wants a projector next Friday. Which screen do you open first?
6. What colour is a Confirmed booking on the Calendar?
7. Where do you hand an item to the customer?
8. What is a deposit for?
9. How do you make a booking for the same customer again with new dates?
10. Who should change a rate card?

### Answers

1. An item is what you advertise (Canon R6 kit). A unit is one real copy (CAM-01).
2. From the rate card of the item. Nobody types it.
3. It reserves the unit for a short time so nobody else can book it.
4. **Confirm**, on the booking page.
5. **Availability**: enter the dates and press Search.
6. Blue.
7. On **Handovers**, in the To hand out column.
8. It guards against damage or loss and is given back when the item returns safely.
9. **Book again** on the booking page.
10. Only a manager, because it changes the price for everyone.

> **Check yourself.** 8 to 10: go to Level 2, Everyday. 5 to 7: reread chapters 11 to 14. Below 5: do the practice day again, slowly.


## 25. When something goes wrong

### Forms and buttons

| Problem | Likely reason | What to do |
|---|---|---|
| Save is grey | A required field (star) is empty | Fill every starred field |
| Nothing happens on click | The page is waiting for the server | Wait 3 seconds, refresh, check Activity |
| A red message appears | A rule was broken | Read it. It names the problem |

### Bookings and availability

| Problem | Likely reason | What to do |
|---|---|---|
| No units in Availability | All booked, or the item has no units | Try other dates; check Units |
| The hold disappeared | It ran out of time | Check availability and book again |
| Price looks wrong | Wrong days or rate card | Check dates; tell your manager |

### Customers and screens

| Problem | Likely reason | What to do |
|---|---|---|
| Cannot find the customer | Spelling, or not created yet | Search part of the name, then add |
| A page is empty | No data yet, or a filter is on | Clear the filters at the top |
| The screen looks old | The browser kept an old copy | Press Ctrl+Shift+R |

### The calm routine

1. **Stop** Do not press the button again and again.
2. **Look** Read the message. Check the booking Activity: it may already have worked.
3. **Ask** Send the manager the booking number, what you pressed and what you expected.


## 26. Cheat sheets

### Make a booking

1. **Availability** Dates, Search.
2. **Bookings, Create** Customer, type, dates, item.
3. **Check the price** Right panel.
4. **Save and hold** Status: Hold.
5. **Confirm** When the customer agrees.

### On the day

1. **Handovers** Find the booking.
2. **Check together** Note any damage.
3. **Check out** Item leaves.
4. **Later: To take back** Check, finish.
5. **Create invoice** Record payment.

### Colours and places

**Colours on the Calendar**

| Colour | Meaning |
|---|---|
| Orange | Hold |
| Blue | Confirmed |
| Green | Returned |
| Red | Blocked |

**Where to find it**

| I want to | Open |
|---|---|
| See today | Dashboard, Today board |
| See all dates | Calendar |
| Find what is free | Availability |
| Give or take back | Handovers |
| Read a guide | Help |


## 27. Checklist and what is next

### What you can do now

You can now find your way around, add things you rent, serve a customer from question to invoice, and ask the app for help. That is Level 1.

- [ ] I can sign in and read the Dashboard
- [ ] I know item, unit and type apart
- [ ] I can add an item, a unit and a customer
- [ ] I can check availability before I promise
- [ ] I can make, hold and confirm a booking
- [ ] I can read the Calendar and its colours
- [ ] I can hand over and take back
- [ ] I know where deposit and invoice are
- [ ] I can change or cancel a booking
- [ ] I know where Help is

### Next: Level 2, Everyday

| You will learn | Screens |
|---|---|
| Work faster with the calendar and filters | Calendar, Bookings |
| Deposits, damage and returns in depth | Handovers |
| Invoices, payment plans and reports | Billing calendar |
| The customer portal | My bookings |

> **Good to know.** Level 2 starts where this one ends. Keep your practice site: the same demo data is used there.

