# VuliStudy — Privacy Notice

**Version 1.0 — 29 November 2026**

This explains what information VuliStudy holds about you, why, who else sees it,
how long it is kept, and what you can make me do about it.

It is written to be read, not to be skipped. If anything here is unclear, email
me and I will explain it.

---

## The short version

- **I do not collect your email address, your real name, your phone number,
  your date of birth, or your GPS or precise location.** I never have. There is
  nothing to leak, because it was never asked for.
- I do hold two things that say roughly where you are: **your time zone**, and
  **your IP address in the administrative log**. Neither is precise, but both
  are location signals and it would be dishonest to call them nothing.
- I hold your **username, a hashed password, your study times, your game
  progress, your chat messages, and your profile picture** if you set one.
- Your **profile picture, username, study totals and streak are shown to other
  users.** Everything else is not.
- Your **study data is sent to an AI company** if — and only if — you use the
  VuliStudy+ AI Agent.
- **You can delete your account yourself at any time.** Most account data is
  deleted immediately, with the limited exceptions explained below.
- You can complain about me to the **Information Commissioner's Office**, free.

---

## 1. Who is responsible for your data

The data controller is **Ethan, trading as BadaDev**, in the United Kingdom.

Contact: **badadevhere@gmail.com**

VuliStudy is run by one individual, not a company. It is not required to have a
Data Protection Officer, and does not have one. Data protection questions go to
the address above.

---

## 2. What I collect, and why

### 2.1 Your account

| What | Why | Lawful basis |
|---|---|---|
| Username | It is your identity in the app, and it is shown to other users | Contract |
| Password, stored hashed (PBKDF2-SHA256, 200,000 iterations, per-user salt) | So you can log in. **I cannot read your password** | Contract |
| Account creation date, last active time | Streaks, inactivity handling, anti-cheat | Contract / legitimate interests |
| Time zone offset | So "today" means your today and not UTC | Contract |
| Premium, banned and active flags | Access to features, enforcement | Contract / legitimate interests |

### 2.2 Study data

Study session times and lengths, daily and weekly totals, focus sessions,
manually logged sessions, streaks, longest session, and your to-do list.

**Why:** this is what the app is for. **Lawful basis:** contract.

### 2.3 Game data

Coins, carrots, happiness, items owned, cosmetics, backgrounds, revivals,
rebirths, and leaderboard position.

**Why:** to run the game. **Lawful basis:** contract.

### 2.4 Things you write

- **Chat messages** you send in group chats.
- **Chat names** you create.
- **Suggestions and feedback** you submit.
- **To-do items** you add.
- **Reports** you make, and reports other people make about you. A report
  includes a copy of what was reported — the message, the chat's recent
  messages, or the profile picture — as it was at the moment of reporting, so
  that it can still be judged if the original is later changed or deleted.
- **Who you have blocked.** Nobody is told that you blocked them.
- **Data protection complaints** you send, and my notes on handling them.

**Why:** to deliver them to the people they are meant for, to act on
feedback, and to keep people safe. **Lawful basis:** contract; legitimate
interests for moderation and reports; legal obligation for data protection
complaints.

### 2.5 Your profile picture

If you set one, the image is stored and shown to other users.

**The file you send is not the file that is stored.** The server decodes the
picture, shrinks it to at most 256 × 256 pixels, and saves a brand new JPEG
from the pixels alone. Everything else the original file carried is thrown
away — including any **GPS location** a phone camera wrote into it, the camera
model, and the date it was taken. Pictures uploaded before this was in place
have been reprocessed the same way.

**Why:** to display it to you and to other users. **Lawful basis:** consent —
you choose whether to set one, and you can remove it at any time.

### 2.6 Technical and security data

| What | Why |
|---|---|
| Device identifier and device secret | To sign requests, so someone cannot impersonate your account |
| Login session tokens, platform, last seen | To keep you logged in |
| Request nonces and timestamps | To stop replayed or forged requests |
| Rate limit counters | To stop spam and abuse |
| Processed event records | To stop the same action being counted twice |
| **IP addresses in the admin audit log** | To record administrative actions and investigate abuse |
| App error and crash reports | To fix bugs |
| When you confirmed you are 13 or over, and which version of the Terms you accepted and when | To show that the agreement was actually made |

**Lawful basis:** legitimate interests — keeping the service working, secure,
and fair for everyone using it, including you.

### 2.7 What I do NOT collect

For the avoidance of doubt, VuliStudy does not ask for or store:

- your email address;
- your real name;
- your date of birth;
- your phone number;
- your address or your school;
- **GPS or precise location data** - the app never requests location permission;
- contacts, photos library, microphone or camera access beyond a picture you
  deliberately choose;
- advertising identifiers.

**Two honest qualifications.** Your **time zone offset** is stored so that
"today" means your today, and your **IP address** is recorded in the
administrative log when an admin action affects your account. An IP address
gives a rough idea of what region you are in, and a time zone gives a rough
idea of what part of the world you are in. Neither is GPS and neither is
precise, but both are location-related data, so they are listed properly in
sections 2.1 and 2.6 rather than hidden behind a claim to collect "no location".

**There are no adverts in VuliStudy, no advertising trackers, and no analytics
SDKs. Your data is not sold, rented, or shared for marketing. Ever.**

---

## 3. What other users can see

| Visible to other users | Not visible to other users |
|---|---|
| Your username | Your password (nobody, including me, can read it) |
| Your profile picture | Your to-do list |
| Your total study minutes | Your device information |
| Your streak | Your IP address |
| Your leaderboard position: to your friends always, and to everyone **only if you turn on "Show me on the global leaderboard"** | Your suggestions and feedback |
| Messages you send, to that chat's members | Messages from chats they are not in |
| | Whether you have blocked them, or reported them |

If that is more than you want shared, do not set a profile picture, and pick a
username that is not your real name.

---

## 4. Who else your data goes to

VuliStudy is run using other companies' services. They process data on my
instructions.

| Who | What they get | Why |
|---|---|---|
| **Render** | Everything the app sends, in transit | It runs the server |
| **Supabase** | Everything stored | It is the database |
| **OpenRouter**, and whichever of the AI companies listed below actually answers | **Only if you use the AI Agent:** your username; how long your account has existed; your total study time, streak and rebirths; your daily study minutes for the last 7 days; the subjects you track; your to-do list (each task's name, deadline, and whether it is done); your timers and alarms (their labels and when they go off); your app settings; your local date, time and time zone; your answers to the in-app study survey; and what you and the Agent have said in that conversation | To write the plan you asked for, and so the Agent can act on your tasks, timers and settings when you ask it to |
| **Discord** | Suggestions and crash reports you submit, and an alert when a report or complaint arrives (the alert contains no names and no message text) | They are delivered to me through a Discord webhook |
| **Resend** | Alerts emailed to me, which may quote a suggestion or an error | So I find out when something breaks |

**The AI models VuliStudy is configured to use**, in the order it tries them:

1. **Google** - Gemini 2.5 Flash Lite
2. **DeepSeek** - DeepSeek V3.2
3. **Anthropic** - Claude Haiku 4.5
4. **Z.ai** - GLM 5.3 Flash

A request goes to the first of these that answers, so your study data may be
processed by any one of them. If this list changes in the app, this notice must
change with it.

**Your study data is not used to train AI models.** VuliStudy's OpenRouter
account is configured to refuse any endpoint that trains on request data, paid
or free, and to refuse any endpoint that publishes prompts to public datasets.
That is an account-level setting, not a promise about good behaviour.

**It may, however, be stored briefly by the AI company that answers.** Being
refused for training is not the same as not being kept. AI providers commonly
retain requests for a short period - typically around 30 days - to detect abuse
of their own services. VuliStudy does not currently require zero-retention
routing, so this applies.

**Your chat messages are never sent to the AI provider.** Neither is your
password, your IP address, or your profile picture. Your **username is sent**,
so the Agent can talk to you by name — one more reason to pick a username that
is not your real name. The AI feature receives only what is listed in the
table above.

### 4.1 Data leaving the UK

Some of these companies are based outside the UK, or run servers outside it.
That means your data may be transferred internationally.

| Who | Where the data is processed | Safeguard |
|---|---|---|
| **Supabase** (the database) | London, United Kingdom | Your stored data stays in the UK |
| **Render** (the server) | Oregon, United States | The safeguards in Render's data processing terms |
| **OpenRouter** | United States | Standard contractual clauses, as set out in OpenRouter's privacy policy |
| **The AI company that answers** | Usually the United States. Some hosts of the DeepSeek and GLM models are in other countries, **including China** | VuliStudy has no direct contract with these hosts; it relies on OpenRouter's terms with them |
| **Discord** | United States | The UK Extension to the EU–US Data Privacy Framework, and the UK addendum to standard contractual clauses |
| **Resend** | United States | The UK Extension to the EU–US Data Privacy Framework, and the UK addendum to standard contractual clauses |

**To be straight about the weakest link:** I cannot control which AI host
answers a given request, and some of them are in countries the UK has not
judged to protect data to UK standards. That is why the AI only receives the
limited data listed in the table above, never your chat messages, and only
when you choose to use the AI Agent.

### 4.2 Other disclosures

I may also share information where I am legally required to, or where it is
necessary to protect someone:

- with the **police or another authority**, where the law requires it or where
  someone is at risk of serious harm;
- with **Ofcom**, in connection with my duties under the Online Safety Act 2023;
- where necessary to investigate a serious breach of the Terms of Use.

---

## 5. Automated decisions

Some things happen automatically, without a person looking:

- **Anti-cheat.** If a claimed study session does not fit against the server's
  own clock, the credited time is automatically reduced.
- **Rate limits.** Too many requests in a short time are automatically blocked
  for a period.
- **The AI Agent.** If you use it, it can add, edit and complete tasks, set and
  stop timers and alarms, and change some app settings, based on what you ask
  it. It cannot delete anything, start or stop a study session, use the shop,
  message anyone, or change your privacy or account settings. Every change it
  makes is shown to you with an Undo button.

These affect your progress in a game, or how your own app is set up. They are
not decisions about your legal rights.

**Bans and account deletions are decided by a person — me — not automatically.**

If an automated system has got it wrong, tell me and I will look at it myself
and fix it. You can also appeal under section 7 of the Terms of Use.

---

## 6. How long things are kept

| What | Kept for |
|---|---|
| Your account, study history and game progress | **For as long as your account exists.** Your study history is the whole point of the app; deleting it after a fixed period would break it. It goes when your account goes |
| Chat messages | **24 months** from being sent, or until you delete your account, whichever comes first |
| Login sessions and device records | Until they expire, you log out, or you delete your account |
| Nonces, rate limit counters, processed event records | **30 days** |
| Admin audit log, including IP addresses | **12 months** |
| App error and crash reports | **90 days** |
| Reports, including the copy of what was reported | Until a decision is made, then **12 months** after that |
| Blocks | Until you unblock the person, or either account is deleted |
| Record that an account was banned (username and date only) | **3 years**, so a ban can actually be enforced |
| Backups | **None are kept.** VuliStudy's database is on a plan with no automatic backups, so deleted data is gone straight away. If that changes, this row will say how long backups are kept |
| Records of a data protection complaint | **3 years** after the complaint is closed, because the ICO can ask to see them |

Everything above with a fixed period is deleted automatically, by a job that
runs on the server once a day. It is not a promise to remember to do it.

---

## 7. Deleting your account

You can delete your account yourself, in the app, at any time. You do not have
to ask me and you do not have to give a reason.

When you do, this is removed:

- your account and password;
- your study data, streaks and to-do list;
- your game progress and items;
- your profile picture;
- your chat memberships and friend connections;
- your sessions and device records.

**Your chat messages are deleted too.** They are removed from every chat you
sent them in, and other members of those chats will see them disappear.

**What may survive, and why:**

- **Group chats you created continue to exist**, if other people are in them.
  The chat itself stays so that everyone else's messages are not destroyed by
  one person leaving. **Your messages inside it are still deleted** - the chat
  survives, your content does not.
- **A record that the account was banned**, if it was - the username and the
  date, so a banned person cannot simply re-register.
- **Reports** you made, or that were made about you, for the periods in
  section 6. Deleting an account must not be a way to make a report about it
  disappear.
- **Anything I am legally required to keep**, for example in connection with a
  report of illegal content, or a data protection complaint.

---

## 8. Your rights

Under UK data protection law you have the right to:

| Right | What it means |
|---|---|
| **Be informed** | This document |
| **Access** | Ask for a copy of everything I hold about you |
| **Rectification** | Have wrong information corrected |
| **Erasure** | Have your data deleted — the app does this yourself, instantly |
| **Restrict processing** | Ask me to hold your data but stop using it |
| **Portability** | Get your data in a machine-readable format |
| **Object** | Object to processing based on legitimate interests |
| **Withdraw consent** | Where consent is the basis — for example, remove your profile picture |

**To use any of these, email badadevhere@gmail.com.**

- It is **free**.
- I will reply **within one month**. That is a legal deadline, not a target.
- I may need to check you are who you say you are first, which for VuliStudy
  normally means proving you control the account.

If you think I have handled your personal data wrongly, that is a **complaint**
rather than a request, and it has its own process and its own deadlines. See
section 13.

---

## 9. Children

VuliStudy is a study app. Most of the people who use it are school-age, and it
is designed on that basis.

- **The minimum age is 13.** You are asked to confirm you are 13 or over when
  you first open the app, before an account is created, and that confirmation
  is recorded against the account. If I find out an account belongs to someone
  under 13, I delete it.
- I do not use photo ID, facial age estimation, or any other formal age
  verification. For a free study app with no adult content that would be
  disproportionate, and it would mean collecting far more personal data about
  children than the app currently holds.
- No email address, real name, date of birth or location is collected, which is
  deliberate — the safest data is the data you never hold.
- Profile pictures are checked by inspecting the real file contents, not the
  claimed file type, and are then rebuilt from their pixels alone, so **no
  location or other hidden data inside a photo is ever stored or shown**.
- Anyone can be **blocked** from their profile or from a chat message. A block
  stops friend requests, stops them adding you to chats, and hides their
  messages from you. They are not told.
- There is no advertising, no profiling for advertising, and no data sold to
  anyone.
- Reports about content involving a child are prioritised. See section 5 of the
  Terms of Use.

**The global leaderboard is off unless you turn it on.** Your friends can
always see your position on the friends board, because those are people you
chose. Strangers only see your name, streak and study time on the global and
weekly boards if you tick **"Show me on the global leaderboard"** — at signup,
or later in Settings → Privacy & safety. You can turn it off again at any time.

If you are a parent or carer and you have a concern about your child's account,
email **badadevhere@gmail.com**.

---

## 10. Security

What is actually in place:

- Passwords are hashed with PBKDF2-SHA256, 200,000 iterations, with a per-user
  salt, and compared in constant time. Plain passwords are never stored.
- Every API request is signed (HMAC) and carries a one-time nonce, so requests
  cannot be replayed or forged.
- Login tokens are bound to a device and expire.
- Uploaded images are checked by inspecting the actual file contents, not the
  file type the app claims, so a file cannot lie about what it is. The image
  is then rebuilt from its pixels alone, so nothing hidden inside the original
  file is kept - see section 2.5.
- Administrative actions are logged.

No system is perfectly secure, and I am not going to claim otherwise.

---

## 11. If there is a data breach

If personal data is lost or exposed in a way that risks your rights, I will:

- report it to the **Information Commissioner's Office within 72 hours** of
  becoming aware of it, where the law requires it;
- tell affected users **without undue delay** where there is a high risk to
  them, explaining plainly what happened, what it means, and what to do;
- publish what went wrong and what changed as a result.

---

## 12. Storage on your device

VuliStudy stores data on your own device so the app works offline and
remembers you — your login token, your settings, your to-do list, your timers
and alarms, and a cached copy of your progress. When the AI Agent adds or
changes a task, timer, alarm or setting, that change is made here, on your
device.

This is **not** advertising tracking, and none of it is shared with third
parties.

Clearing the app's storage or uninstalling the app removes the locally stored
copy **from that device**. It does **not** delete your VuliStudy account or
anything held on the server. To do that, use the delete option in the app
(section 7).

---

## 13. Complaining about how your data has been handled

**You have a statutory right to complain to me directly**, and I have legal
duties about how I handle that complaint. This is separate from, and does not
replace, your right to go to the regulator.

### How to complain

- Email **badadevhere@gmail.com** with **COMPLAINT** in the subject line, or
- in the app, go to **Settings → Privacy & safety → Data protection complaint**.
  You get a reference number straight away, in the app, and the outcome is sent
  to the same place.

Tell me what happened and what you think went wrong. You do not need to quote
any law or use any particular form of words.

### What I must do, and by when

| Stage | Deadline |
|---|---|
| **Acknowledge** your complaint in writing | **Within 30 days** of receiving it |
| **Investigate** it - make appropriate enquiries into the subject matter | Without undue delay |
| **Keep you informed** of progress | As the investigation goes on |
| **Tell you the outcome** | Without undue delay once I have reached one |

I also keep a record of every complaint: when it arrived, how and when I
acknowledged it, what I did about it, and what I decided. The ICO can ask to
see those records.

### Going to the regulator instead, or as well

You can complain to the Information Commissioner's Office at any time. You do
**not** need my permission, and you do **not** have to come to me first - though
the ICO will normally expect you to have tried.

**Information Commissioner's Office**
Wycliffe House, Water Lane, Wilmslow, Cheshire, SK9 5AF
Helpline: 0303 123 1113
ico.org.uk/make-a-complaint

---

## 14. Changes

If this notice changes in a way that matters, I will tell you in the app before
it takes effect. The version and date at the top say which version you are
reading.

---

*VuliStudy Privacy Notice, version 1.0, 29 November 2026.*
