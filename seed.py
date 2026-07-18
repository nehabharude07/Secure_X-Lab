"""
seed.py - Initializes the SQLite database for SecureX Lab.

Run this once before starting the app (or whenever you want to reset data):
    python seed.py

It will:
  1. Create all tables from schema.sql
  2. Load the CSV datasets from /dataset into the database
     (this is WHERE new datasets should be added - see README.md "Dataset" section)
  3. Insert learning paths, courses (with real embeddable YouTube videos), labs,
     quizzes and large (20+ question) quiz banks
  4. Create demo accounts for each role (student / instructor / admin)
"""
import csv
import os
import sqlite3
from werkzeug.security import generate_password_hash

import db as _db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = _db.DB_PATH  # single source of truth - respects the DB_PATH env override
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")
DATASET_DIR = os.path.join(BASE_DIR, "dataset")

os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

# ---------------------------------------------------------------------------
# Real, embeddable YouTube videos (verified public course videos).
# Stored as embed-ready URLs so <iframe src="..."> just works.
#
# >>> TO CHANGE/REPLACE A VIDEO: edit the constants below, OR edit the
#     `video_url` value directly per course further down in this file
#     (see the `courses` list). Format must be: https://www.youtube.com/embed/VIDEO_ID
#     (the VIDEO_ID is the part after "v=" in a normal youtube.com/watch?v=... URL).
# ---------------------------------------------------------------------------
YT_CYBER_BASICS = "https://www.youtube.com/embed/U_P23SqJaDc"   # Cyber Security Full Course for Beginners
YT_LINUX = "https://www.youtube.com/embed/pkZEKIXe3u4"           # Linux For Beginners - Full Course
YT_NETWORKING = "https://www.youtube.com/embed/qiQR5rTSshw"      # Computer Networking Full Course (Neso Academy)

# ---------------------------------------------------------------------------
# Quiz question banks - 20 questions per quiz, format:
# (question, option_a, option_b, option_c, option_d, correct_option, explanation)
# ---------------------------------------------------------------------------
QUESTION_BANKS = {

    "Introduction to Cybersecurity": [
        ("What does the 'C' in the CIA triad stand for?", "Confidentiality", "Currency", "Control", "Cloud", "a", "Confidentiality ensures data isn't disclosed to unauthorized parties."),
        ("What does the 'I' in the CIA triad stand for?", "Internet", "Integrity", "Identity", "Isolation", "b", "Integrity means data hasn't been altered without authorization."),
        ("What does the 'A' in the CIA triad stand for?", "Authentication", "Access", "Availability", "Audit", "c", "Availability means systems/data are accessible when needed."),
        ("Which of these is an example of a threat actor?", "A firewall", "A hacker group", "An antivirus update", "A VPN", "b", "A hacker group is an entity that can carry out an attack."),
        ("What is a 'vulnerability' in cybersecurity?", "A patched system", "A weakness that can be exploited", "A type of firewall", "An encrypted file", "b", "A vulnerability is a flaw an attacker could exploit."),
        ("What is the difference between a threat and a risk?", "They are identical", "A threat is a danger; risk is the likelihood and impact of that danger", "A risk is only physical", "A threat only applies to malware", "b", "Risk = likelihood x impact of a threat being realized."),
        ("Which is the best example of 'least privilege'?", "Giving every employee admin rights", "Giving users only the access they need for their job", "Sharing one admin password for convenience", "Disabling all logins", "b", "Least privilege limits access to only what's necessary."),
        ("What is social engineering?", "Building secure networks", "Manipulating people into revealing information or taking action", "Encrypting social media", "A firewall configuration technique", "b", "Social engineering exploits human trust rather than technical flaws."),
        ("What is two-factor authentication (2FA)?", "Using two passwords", "Combining two independent proofs of identity", "Logging in twice", "A type of firewall", "b", "2FA combines something you know with something you have/are."),
        ("Which of these is a 'defense in depth' example?", "Relying only on antivirus", "Layering firewalls, antivirus, training and monitoring together", "Using one strong password everywhere", "Disabling all security tools", "b", "Defense in depth uses multiple overlapping layers of protection."),
        ("What does 'encryption' do to data?", "Deletes it permanently", "Converts it into unreadable form without the correct key", "Compresses it for storage", "Backs it up automatically", "b", "Encryption scrambles data so only authorized parties can read it."),
        ("What is a zero-day vulnerability?", "A bug found and patched immediately", "A flaw unknown to the vendor with no patch yet available", "A virus that spreads in zero seconds", "An expired certificate", "b", "Zero-days are unknown flaws attackers can exploit before a fix exists."),
        ("What is the purpose of a security policy?", "To slow down employees", "To define rules and expectations for protecting an organization's assets", "To replace firewalls", "To track employee attendance", "b", "Policies set the standards and expectations for security behavior."),
        ("Which best describes 'authentication'?", "Deciding what a user can access", "Verifying who a user claims to be", "Encrypting network traffic", "Logging user activity", "b", "Authentication confirms identity before granting access."),
        ("Which best describes 'authorization'?", "Verifying identity", "Deciding what an authenticated user is allowed to do", "Encrypting a password", "Backing up a database", "b", "Authorization controls permissions after identity is verified."),
        ("What is a common goal of a Denial-of-Service (DoS) attack?", "Steal data quietly", "Make a service unavailable to legitimate users", "Encrypt files for ransom", "Install a keylogger", "b", "DoS attacks overwhelm a system so it can't serve real users."),
        ("Why is regular software patching important?", "It slows down the system for security", "It fixes known vulnerabilities before attackers can exploit them", "It's only needed once a year", "It replaces the need for firewalls", "b", "Patches close known security holes attackers actively target."),
        ("What is 'phishing' most closely related to?", "Malware that self-replicates", "Social engineering via deceptive messages", "A type of firewall rule", "A network protocol", "b", "Phishing tricks people into giving up info or clicking malicious links."),
        ("What does a SOC (Security Operations Center) primarily do?", "Sell security software", "Monitor, detect, and respond to security incidents", "Manufacture hardware firewalls", "Write company marketing content", "b", "A SOC continuously monitors for and responds to threats."),
        ("Which is an example of 'something you have' in authentication?", "A password", "A fingerprint", "A one-time code from an authenticator app", "Your date of birth", "c", "A hardware/app-generated OTP is a possession factor."),
    ],

    "Understanding Common Cyber Threats": [
        ("What is ransomware?", "Software that speeds up your PC", "Malware that encrypts files and demands payment to unlock them", "A type of firewall", "A password manager", "b", "Ransomware locks victims out of data until a ransom is paid."),
        ("What is a botnet?", "A single infected computer", "A network of compromised devices controlled by an attacker", "A antivirus scanning tool", "A type of VPN", "b", "Botnets are armies of infected machines used for attacks like DDoS."),
        ("What best describes a Trojan horse malware?", "Malware disguised as legitimate software", "A firewall rule", "A network protocol", "An encryption algorithm", "a", "Trojans trick users into installing them by appearing legitimate."),
        ("What is a keylogger designed to do?", "Speed up typing", "Secretly record keystrokes to steal credentials", "Encrypt keyboard input", "Clean temporary files", "b", "Keyloggers capture what a victim types, including passwords."),
        ("What distinguishes a worm from a virus?", "Worms need a host file to spread; viruses don't", "Worms self-replicate and spread without needing a host file", "Worms only affect mobile phones", "There is no difference", "b", "Worms spread autonomously across networks, unlike viruses needing a host."),
        ("What is spyware primarily used for?", "Speeding up downloads", "Secretly monitoring a user's activity", "Managing passwords", "Blocking pop-up ads", "b", "Spyware covertly gathers information about a user's activity."),
        ("What is a Distributed Denial-of-Service (DDoS) attack?", "A single attacker overwhelming a server", "Many compromised systems flooding a target to make it unavailable", "A phishing email campaign", "A firewall misconfiguration", "b", "DDoS uses many sources (often a botnet) to overwhelm a target."),
        ("What is 'credential stuffing'?", "Creating strong new passwords", "Using leaked username/password pairs to try logging into other sites", "Encrypting stored credentials", "A firewall feature", "b", "Attackers reuse breached credentials against other services."),
        ("What is a man-in-the-middle (MITM) attack?", "An attacker secretly intercepting communication between two parties", "A malware that deletes files", "A firewall bypass technique only for VPNs", "A type of strong encryption", "a", "MITM attackers secretly relay/alter communication between two victims."),
        ("What is 'typosquatting'?", "A firewall rule type", "Registering misspelled domains to trick visitors", "A password policy", "A type of malware scanner", "b", "Attackers register lookalike domains hoping for mistyped visits."),
        ("What does 'adware' primarily do?", "Encrypts a user's hard drive", "Displays unwanted advertisements, sometimes tracking behavior", "Steals banking credentials directly", "Blocks internet access", "b", "Adware bombards users with ads and may track browsing habits."),
        ("What is a 'logic bomb'?", "A firewall alert", "Malicious code that triggers when a specific condition is met", "A type of antivirus signature", "A network cable fault", "b", "Logic bombs lie dormant until a trigger condition activates them."),
        ("What is 'watering hole' attack?", "Poisoning a company's water supply", "Compromising a website frequently visited by the target group", "A denial-of-service technique", "A social media scam only", "b", "Attackers compromise sites their targets are likely to visit."),
        ("What best describes 'insider threat'?", "An external hacker only", "A risk posed by employees or trusted parties misusing access", "A type of firewall", "A network cable issue", "b", "Insider threats come from people who already have legitimate access."),
        ("What is 'business email compromise' (BEC)?", "A firewall feature", "Impersonating executives/vendors via email to trick employees into wire transfers", "A type of antivirus", "A VPN protocol", "b", "BEC scams impersonate trusted senders to authorize fraudulent payments."),
        ("What is the main risk of using public Wi-Fi without a VPN?", "Slower speeds only", "Traffic can potentially be intercepted by others on the network", "Higher electricity bills", "Automatic malware installation", "b", "Unencrypted public networks make traffic easier to intercept."),
        ("What is 'drive-by download'?", "Downloading a file you clicked on purpose", "Malware automatically downloaded just by visiting a compromised site", "A slow internet connection", "A firewall log entry", "b", "Drive-by downloads happen without explicit user action or consent."),
        ("What does 'exploit' mean in security?", "A patch that fixes a bug", "Code or technique that takes advantage of a vulnerability", "A firewall setting", "An antivirus update", "b", "An exploit leverages a vulnerability to cause unintended behavior."),
        ("What's the safest response to an unexpected email attachment from an unknown sender?", "Open it to see what it is", "Don't open it; verify the sender through another channel first", "Forward it to coworkers", "Reply asking for more details", "b", "Unverified attachments are a top malware delivery method."),
        ("Which threat is most associated with 'fileless malware'?", "It runs in memory using legitimate tools, avoiding disk-based detection", "It only affects printers", "It requires a physical USB drive", "It cannot spread over a network", "a", "Fileless malware abuses legitimate processes, making it harder to detect."),
    ],

    "Building Strong Passwords": [
        ("Which password is strongest?", "password123", "Tr0ub4dor&3xplore!", "qwerty", "123456", "b", "Length + unpredictability + symbols make it far harder to crack."),
        ("Why is password reuse dangerous?", "It slows down login", "One breach exposes all reused accounts (credential stuffing)", "It uses more memory", "It is illegal", "b", "If one site is breached, attackers try the same password elsewhere."),
        ("What is a passphrase?", "A single common word", "A sequence of random words strung together for length and memorability", "A four-digit PIN", "A username", "b", "Passphrases like 'correct-horse-battery-staple' are long and memorable."),
        ("What is the recommended minimum length for a strong password today?", "4 characters", "6 characters", "12+ characters", "It doesn't matter", "c", "Longer passwords are exponentially harder to brute-force."),
        ("What is a password manager used for?", "Sharing passwords publicly", "Generating and securely storing unique passwords per account", "Speeding up your internet", "Blocking phishing emails", "b", "Password managers make unique, strong passwords practical to use."),
        ("What is 'salting' a password?", "Adding random data before hashing to prevent identical hashes for identical passwords", "Making a password taste better", "Encrypting a password twice", "Removing special characters", "a", "Salting defeats precomputed hash (rainbow table) attacks."),
        ("Why should you avoid using personal info (birthday, pet name) in passwords?", "It's harder to type", "Attackers can guess it from social media/public info", "It takes longer to save", "It's against the law", "b", "Publicly available info makes targeted guessing easier."),
        ("What is 'password spraying'?", "Trying one common password across many accounts", "Trying every possible password on one account", "Encrypting a password database", "A type of firewall rule", "a", "Spraying avoids lockouts by trying few passwords across many accounts."),
        ("What does MFA/2FA add beyond a password?", "Nothing extra", "An additional verification step (e.g. OTP, biometric)", "A password expiration date", "A password history log", "b", "Extra factors mean a stolen password alone isn't enough to log in."),
        ("What is 'brute-force' attack?", "Guessing based on personal info only", "Systematically trying many password combinations until one works", "Phishing via email", "Intercepting network traffic", "b", "Brute-force tries combinations exhaustively, favoring longer/complex passwords."),
        ("Which practice improves password security the most across many accounts?", "Reusing one strong password everywhere", "Using a unique password per account via a password manager", "Writing all passwords on a sticky note", "Using only your name and birth year", "b", "Uniqueness limits the blast radius of any single breach."),
        ("What's a 'rainbow table' attack?", "A colorful UI theme", "Using precomputed hash tables to reverse password hashes quickly", "A firewall rule set", "A network scanning technique", "b", "Rainbow tables speed up cracking unsalted hashed passwords."),
        ("How often should you change a strong, unique, un-compromised password?", "Every single day", "Only when there's evidence of compromise (per modern NIST guidance)", "Every hour", "Never check at all", "b", "Forced frequent changes often lead to weaker, predictable passwords."),
        ("What should you do if a service you use reports a data breach?", "Ignore it, nothing to worry about", "Change that password immediately, and anywhere else it was reused", "Delete your account without changing anything", "Wait a year to see if it matters", "b", "Prompt password changes limit exposure from breached credentials."),
        ("Which is an example of a weak password pattern?", "8x$qL2!v9(bR", "Sequential patterns like 'abcd1234' or 'password1'", "A random 16-character passphrase", "A password manager-generated string", "b", "Predictable, common patterns are cracked almost instantly."),
        ("What's the benefit of passkeys (FIDO2/WebAuthn) over passwords?", "They are shorter and easier to guess", "They use public-key cryptography, resistant to phishing and reuse", "They require no device at all", "They eliminate the need for any authentication", "b", "Passkeys can't be phished the way typed passwords can."),
        ("What does 'account lockout policy' help prevent?", "Users forgetting passwords", "Brute-force and password spraying attacks", "Data encryption failures", "Software licensing issues", "b", "Lockouts slow or stop repeated automated guessing attempts."),
        ("Why are dictionary words alone weak as passwords?", "They're too long to remember", "Attackers use dictionary-based cracking tools that try common words quickly", "They can't be typed on all keyboards", "They expire faster", "b", "Dictionary attacks quickly try every common word and variant."),
        ("What is 'entropy' in the context of passwords?", "How fast you can type it", "A measure of unpredictability/randomness, the higher the stronger", "The password's expiration date", "The number of times it's been reused", "b", "Higher entropy means more possible combinations to guess."),
        ("Which of these is the safest way to share a password with a coworker (if unavoidable)?", "Over public chat/email", "Via a secure password manager's sharing feature", "Written on a whiteboard", "Posted in a shared spreadsheet", "b", "Password managers share credentials without exposing the plaintext."),
    ],

    "Spotting Phishing Emails": [
        ("Which is a common phishing red flag?", "A personalized greeting from a known colleague", "Urgent threats to act within hours", "A correctly spelled company domain", "No links in the email", "b", "Urgency pressures victims into acting before thinking carefully."),
        ("What should you check in a suspicious email?", "The sender's actual domain name", "The email's font color", "The time it was sent", "The email's size in KB", "a", "Spoofed/misspelled domains are one of the strongest phishing indicators."),
        ("What is 'spear phishing'?", "A phishing attack targeted at a specific person or organization using personal details", "A random mass email blast", "A firewall bypass technique", "A type of malware scanner", "a", "Spear phishing is personalized, making it more convincing and dangerous."),
        ("What is 'whaling'?", "Phishing that targets high-profile executives", "A type of antivirus", "A firewall rule", "A password policy", "a", "Whaling specifically targets senior executives for high-value fraud."),
        ("Hovering over a link before clicking helps you:", "Download it faster", "See the actual destination URL before visiting it", "Automatically block it", "Report it to your ISP", "b", "The preview reveals mismatched or suspicious destination URLs."),
        ("What is 'smishing'?", "Phishing via SMS text messages", "Phishing via phone calls only", "A firewall vulnerability", "A network protocol", "a", "Smishing uses text messages instead of email to deceive victims."),
        ("What is 'vishing'?", "Phishing via voice calls/voicemail", "Phishing via video content", "A type of malware", "A network scanning tool", "a", "Vishing uses phone calls to trick victims into revealing info."),
        ("Which sender detail is most suspicious?", "yourbank@yourbank.com", "security@yourbank-verify-account.net", "hr@yourcompany.com (matches your actual employer)", "no-reply@yourcompany.com", "b", "Lookalike/unofficial domains are a classic spoofing tactic."),
        ("Why do phishing emails often create a sense of urgency?", "To be more polite", "To rush victims into acting before verifying legitimacy", "It's a legal requirement", "To reduce email size", "b", "Panic and urgency short-circuit careful evaluation."),
        ("What should you do if you accidentally click a phishing link but don't enter data?", "Ignore it completely", "Disconnect from the network and report it to IT/security", "Restart your computer once a month", "Nothing needs to be done", "b", "Quick isolation and reporting limits potential damage."),
        ("What is a QR code phishing attack sometimes called?", "Quishing", "Vishing", "Smishing", "Whaling", "a", "'Quishing' uses malicious QR codes to direct victims to phishing sites."),
        ("Which email attachment type is most commonly abused for malware delivery?", ".txt", ".jpg", ".exe or macro-enabled Office docs (.docm)", ".png", "c", "Executables and macro-enabled documents can run malicious code."),
        ("What is 'email spoofing'?", "Forging the sender address to appear as someone else", "Encrypting an email", "Compressing an email attachment", "Blocking spam automatically", "a", "Spoofing fakes the 'From' field to impersonate a trusted sender."),
        ("If an email claims your account will be closed unless you act now, you should:", "Click the link immediately", "Log in directly via the official website/app, not the email link", "Reply with your password to confirm", "Forward it to friends", "b", "Going directly to the official site avoids malicious redirect links."),
        ("What is a common giveaway in poorly-made phishing emails?", "Perfect grammar and branding", "Spelling/grammar mistakes and inconsistent formatting", "A verified sender address", "A relevant, expected request", "b", "Sloppy language often signals a rushed or foreign-operated scam."),
        ("Why might attackers use a shortened URL (like bit.ly) in phishing emails?", "To make emails load faster", "To hide the real, suspicious destination URL", "It's required for all business emails", "To reduce email size", "b", "Shorteners obscure a malicious destination from casual inspection."),
        ("What is DMARC/SPF/DKIM used for?", "Speeding up email delivery", "Helping verify that an email really came from the claimed domain", "Encrypting email attachments", "Compressing large emails", "b", "These email authentication standards help detect spoofed senders."),
        ("What's the safest action for a suspicious email at work?", "Reply asking if it's legitimate", "Report it to IT/security using the official reporting process", "Forward it to all coworkers", "Open any attachments to investigate", "b", "Reporting lets security teams block and warn others quickly."),
        ("Why do attackers often impersonate well-known brands (PayPal, Microsoft, banks)?", "Because they're easy to hack", "Recognizable brands increase the chance victims trust the email", "Brands pay attackers a fee", "It's required by law", "b", "Trust in a familiar brand lowers a victim's guard."),
        ("What is 'clone phishing'?", "Copying a legitimate previously-delivered email and replacing links/attachments with malicious ones", "Sending the same email twice by mistake", "A firewall duplication error", "A type of ransomware", "a", "Clone phishing reuses a trusted email's look to seem legitimate."),
    ],

    "Configuring Your First Firewall": [
        ("What is the default-safe firewall policy?", "Allow all, deny known bad", "Deny all, allow known good", "Allow everything", "Deny everything permanently", "b", "A 'default deny' policy only allows explicitly approved traffic."),
        ("What is a firewall rule primarily made of?", "Source, destination, port/protocol, and an allow/deny action", "Only a username and password", "A list of websites only", "An antivirus signature", "a", "Rules match traffic attributes and decide whether to allow or block it."),
        ("What is a stateful firewall?", "One that tracks the state of active connections to make smarter decisions", "One that never changes its rules", "One that only blocks known IPs", "A firewall without logging", "a", "Stateful firewalls understand connection context, not just single packets."),
        ("What does 'port 443' typically carry?", "Unencrypted web traffic (HTTP)", "Encrypted web traffic (HTTPS)", "Email traffic", "DNS lookups", "b", "Port 443 is the standard port for HTTPS traffic."),
        ("What does 'port 80' typically carry?", "HTTPS", "HTTP (unencrypted web traffic)", "SSH", "DNS", "b", "Port 80 is the standard port for plain HTTP traffic."),
        ("Why block inbound traffic on port 23 (Telnet) by default?", "It's needed for all web browsing", "Telnet is unencrypted and considered legacy/insecure", "It's required for email", "It's the fastest port", "b", "Telnet sends credentials in plaintext, making it risky."),
        ("What is a DMZ in network security?", "A fully trusted internal zone", "A buffer network segment exposing public services while isolating the internal network", "A type of encryption", "A backup server", "b", "A DMZ isolates public-facing services from the trusted internal LAN."),
        ("What does an Intrusion Prevention System (IPS) do differently from a firewall?", "Nothing, they are identical", "It can actively detect and block malicious traffic patterns, not just rule-based filtering", "It only logs traffic without blocking", "It replaces antivirus entirely", "b", "IPS inspects traffic content/behavior, going beyond simple port/IP rules."),
        ("What is 'port scanning' often used for by attackers?", "Improving their own network speed", "Discovering which services/ports are open on a target", "Encrypting their traffic", "Sending phishing emails", "b", "Scanning reveals potential entry points on a target system."),
        ("Why is RDP (port 3389) often targeted by attackers?", "It's always disabled by default", "Exposed, weakly-secured RDP is a common ransomware entry point", "It only works on Linux", "It cannot be exploited remotely", "b", "Internet-exposed RDP with weak credentials is heavily targeted."),
        ("What does 'egress filtering' control?", "Incoming traffic only", "Outbound traffic leaving your network", "Wireless signal strength", "Password complexity", "b", "Egress filtering restricts what can leave the network, limiting data exfiltration."),
        ("What is a common risk of an overly permissive firewall rule (e.g. allow all from any source)?", "Better performance", "It exposes services to unnecessary attack surface", "Improved logging", "Reduced latency", "b", "Broad rules increase the attack surface unnecessarily."),
        ("What is Network Address Translation (NAT) commonly used for alongside firewalls?", "Encrypting emails", "Hiding internal private IP addresses behind a public IP", "Scanning for malware", "Managing passwords", "b", "NAT masks internal addressing, adding a layer of obscurity."),
        ("Which is a best practice when writing firewall rules?", "Use the broadest possible rules for simplicity", "Be as specific as possible (least privilege for network traffic)", "Never log denied traffic", "Disable the firewall during business hours", "b", "Specific rules reduce unintended exposure."),
        ("What does a 'deny by default, allow by exception' policy protect against?", "Only known threats", "Unknown/unexpected traffic that wasn't explicitly planned for", "Only insider threats", "Physical theft", "b", "It blocks anything not explicitly approved, including unknown risks."),
        ("What is a next-generation firewall (NGFW) typically capable of beyond a traditional firewall?", "Only IP/port filtering", "Application-aware inspection, intrusion prevention, and deep packet inspection", "Only antivirus signatures", "Only VPN termination", "b", "NGFWs inspect traffic more deeply, understanding applications and threats."),
        ("Why should firewall logs be regularly reviewed?", "They are legally required to be deleted immediately", "They can reveal attack attempts and misconfigurations", "They slow down the firewall", "They are only useful for billing", "b", "Logs are key evidence of attempted intrusions or misconfigured rules."),
        ("What happens if a firewall rule set has conflicting rules?", "Nothing, firewalls ignore conflicts", "The first matching rule (in order) is typically applied", "All rules apply simultaneously", "The firewall shuts down", "b", "Most firewalls process rules top-down and stop at the first match."),
        ("What is 'allowlisting' (whitelisting) in firewall terms?", "Blocking a specific list of bad IPs only", "Explicitly permitting only known-good sources/destinations, denying everything else", "Logging all traffic without blocking", "A firewall backup method", "b", "Allowlisting is the strictest, most secure default-deny approach."),
        ("Which port is commonly used for SSH?", "21", "22", "25", "53", "b", "Port 22 is the standard port for SSH remote access."),
    ],

    "Reading Network Traffic Logs": [
        ("A single external IP making thousands of login attempts suggests?", "Normal browsing", "A brute-force attack", "A software update", "DNS caching", "b", "Rapid repeated attempts from one source is a classic brute-force pattern."),
        ("What does an unusually large outbound data transfer at 3 AM often suggest?", "Routine backups only", "Possible data exfiltration by an attacker", "A hardware failure", "A DNS misconfiguration", "b", "Large unexpected transfers, especially off-hours, are exfiltration red flags."),
        ("What is a 'baseline' in network traffic analysis?", "The slowest recorded speed", "Normal expected traffic patterns used to spot anomalies", "A firewall rule", "A type of malware", "b", "Anomalies are detected by comparing traffic to a known-normal baseline."),
        ("What does traffic to a known malicious IP address (threat intel match) indicate?", "Safe, ignore it", "A likely compromise or command-and-control communication", "A DNS lookup error", "A firewall misconfiguration only", "b", "Connections to known-bad IPs strongly suggest compromise."),
        ("What does repeated traffic to the same destination on port 4444 (a common reverse shell port) suggest?", "Normal web browsing", "Possible reverse shell / remote access tool activity", "A printer connection", "A DNS query", "b", "Port 4444 is a well-known default for exploit/reverse-shell tools."),
        ("What is 'beaconing' in network security?", "Sending a single normal request", "Regular, periodic connections from malware to a command-and-control server", "A firewall rule type", "A type of encryption", "b", "Beaconing shows malware 'checking in' with its controller at intervals."),
        ("What does NetFlow/log data typically capture?", "File contents only", "Metadata like source/destination IP, port, protocol, and byte counts", "Only usernames", "Password hashes", "b", "Flow logs record connection metadata, not full packet payloads."),
        ("Which protocol would you expect on port 53?", "HTTP", "DNS", "SSH", "RDP", "b", "Port 53 is the standard port for DNS."),
        ("A spike in DNS requests to random, unfamiliar domains from one host may indicate?", "Normal browsing", "DNS tunneling or malware command-and-control", "A hardware upgrade", "A firewall update", "b", "Malware often abuses DNS to exfiltrate data or reach C2 servers."),
        ("What does an unusually high volume of traffic to a single internal server from many external IPs suggest?", "A backup process", "A possible DDoS attack", "A password reset", "A routine software update", "b", "Many sources flooding one target is a classic DDoS pattern."),
        ("Why is it suspicious to see traffic from an internal server to an external IP on an uncommon port?", "It's always normal", "Servers usually have predictable, limited outbound needs; anomalies suggest compromise", "External traffic is never logged", "It means the firewall is broken", "b", "Unexpected egress traffic can indicate a compromised server."),
        ("What is packet capture (PCAP) used for?", "Compressing files", "Recording full network traffic for deep analysis", "Blocking traffic automatically", "Managing passwords", "b", "PCAP captures raw packets for detailed forensic inspection."),
        ("What does 'lateral movement' look like in network logs?", "Traffic only ever leaving the network", "An attacker's traffic spreading from one internal host to others after initial compromise", "Normal file backups", "DNS resolution failures", "b", "After a foothold, attackers often pivot to other internal systems."),
        ("What is Wireshark primarily used for?", "Sending phishing emails", "Capturing and analyzing network packets in detail", "Managing firewall rules only", "Password cracking", "b", "Wireshark is a widely used packet analysis tool."),
        ("A connection using an outdated/unencrypted protocol like Telnet on a modern network is a sign of?", "Good security hygiene", "Potential misconfiguration or legacy risk worth investigating", "Guaranteed compromise", "A firewall bug", "b", "Legacy insecure protocols increase risk and warrant review."),
        ("What does 'anomaly-based detection' rely on?", "A fixed list of known bad signatures only", "Deviations from an established normal traffic baseline", "Manual log review only", "Physical security cameras", "b", "Anomaly detection flags behavior that differs from the norm."),
        ("What does 'signature-based detection' rely on?", "Behavioral deviation from baseline", "Matching traffic against known patterns of malicious activity", "Random sampling of traffic", "Employee interviews", "b", "Signature detection matches traffic to known-bad patterns/hashes."),
        ("What's a reasonable first step after spotting a suspicious internal-to-external connection on an unusual port?", "Ignore it if the byte count is small", "Investigate the source host and correlate with other logs/alerts", "Immediately format every machine on the network", "Disable all logging", "b", "Correlated investigation confirms whether it's malicious before drastic action."),
        ("Why do analysts care about 'byte count' asymmetry (e.g. huge upload vs tiny download)?", "It never matters", "Large uploads relative to normal use can indicate data exfiltration", "It only affects billing", "It indicates a hardware fault", "b", "Exfiltration often shows as unusually large outbound transfers."),
        ("What is the benefit of centralized log collection (SIEM)?", "It slows down detection", "It correlates logs from many sources to detect patterns a single log can't show", "It replaces the need for firewalls", "It only stores logs for legal reasons", "b", "SIEM correlation reveals attack patterns spanning multiple systems."),
    ],

    "Identifying Malicious Files": [
        ("Which is a red flag when inspecting a file?", "A .pdf file that is actually a renamed .exe", "A file with a creation date", "A file smaller than 1MB", "A file inside a normal folder", "a", "Extension mismatches (disguised executables) are a common malware trick."),
        ("What is a file hash used for in malware analysis?", "Compressing the file", "Uniquely identifying a file to check against known-malware databases", "Encrypting the file", "Renaming the file automatically", "b", "Hashes let analysts quickly compare files to threat intelligence feeds."),
        ("What does an unsigned executable from an unknown publisher suggest?", "It's always safe", "Higher risk - legitimate software is usually digitally signed", "It's guaranteed to be malware", "It's a video file", "b", "Missing/invalid signatures are a common (not definitive) risk indicator."),
        ("What is 'static analysis' of malware?", "Running the file to observe its behavior", "Examining a file's code/structure without executing it", "Deleting the file immediately", "Encrypting the file for storage", "b", "Static analysis inspects the file without running it, avoiding infection."),
        ("What is 'dynamic analysis' of malware?", "Examining code without running it", "Running the file in a controlled/sandboxed environment to observe its behavior", "Renaming the file", "Compressing the file", "b", "Dynamic analysis observes real behavior, usually inside an isolated sandbox."),
        ("Why is a double file extension like 'invoice.pdf.exe' suspicious?", "It's a normal naming convention", "It disguises an executable as a harmless document to trick users", "It means the file is compressed", "It means the file is encrypted", "b", "Windows often hides the real extension, so users see only '.pdf'."),
        ("What does it mean if a small utility-named file is running from a temp/downloads folder?", "Completely normal for system tools", "Suspicious - legitimate system files run from system directories, not temp folders", "It means the antivirus is broken", "It's always a false positive", "b", "Malware often disguises itself with system-sounding names in odd locations."),
        ("What is a 'sandbox' used for in malware analysis?", "Storing passwords", "An isolated environment to safely execute and observe suspicious files", "Compressing large files", "Managing firewall rules", "b", "Sandboxes contain potential malware so it can't harm the real system."),
        ("Why might a file's size seem suspicious?", "Size is never meaningful", "An unusually small 'document' or unusually large 'text file' can hint at hidden payloads", "Bigger files are always safe", "Smaller files are always safe", "b", "Unexpected size relative to file type can be a subtle red flag."),
        ("What is a common indicator of a packed/obfuscated malicious executable?", "Clean, readable code structure", "Compressed/encrypted code designed to evade signature-based detection", "A valid, trusted digital signature", "A .txt extension", "b", "Packing obscures code to slip past traditional antivirus signatures."),
        ("Why do analysts check a file against VirusTotal or similar services?", "To increase file size", "To see if multiple antivirus engines already flag the file as malicious", "To encrypt the file", "To automatically delete it", "b", "Multi-engine scanning quickly reveals if a file is already known-bad."),
        ("What is 'persistence' in malware behavior?", "Malware that only runs once and disappears", "Techniques malware uses to survive reboots and stay active long-term", "A type of firewall rule", "An antivirus feature", "b", "Persistence mechanisms (registry keys, scheduled tasks) keep malware running."),
        ("What does 'C2' (command-and-control) refer to in malware context?", "A file compression method", "The server an attacker uses to control infected machines remotely", "A type of firewall", "A password policy", "b", "C2 servers send commands to and receive data from infected hosts."),
        ("Why is an .scr (screensaver) file attachment in an email suspicious?", "It's a common, safe attachment type for email", "Screensaver files are executables and a known malware disguise", "It only opens image viewers", "It's required for email formatting", "b", "'.scr' files are executables, frequently abused to deliver malware."),
        ("What is 'polymorphic malware'?", "Malware that never changes", "Malware that changes its code/signature to evade detection each time it spreads", "A firewall feature", "A type of encryption standard", "b", "Polymorphic malware mutates to dodge signature-based antivirus."),
        ("Why should you avoid running a suspicious file 'just to see what it does' on your main computer?", "It's completely safe to test", "It can immediately infect/compromise your real system", "It will always be blocked automatically", "Antivirus makes this impossible", "b", "Only isolated sandboxes should be used to safely observe malware."),
        ("What is a 'macro virus'?", "A virus that only affects hardware", "Malicious code embedded in document macros (e.g. Word/Excel) that runs when enabled", "A network protocol", "A firewall rule", "b", "Macro viruses hide in office documents and run when macros are enabled."),
        ("Why do security teams maintain hash blocklists of known malware?", "To speed up downloads", "To quickly flag/block files matching known-malicious hashes", "To compress files automatically", "To manage employee passwords", "b", "Hash blocklists enable fast, automated detection of known threats."),
        ("What does it mean if a file's metadata (author, creation tool) looks inconsistent with its claimed origin?", "Nothing, metadata is unreliable", "It can indicate the file was crafted or tampered with maliciously", "It means the antivirus needs an update", "It's a normal PDF feature", "b", "Metadata inconsistencies can reveal forged or malicious documents."),
        ("What is the safest first step when you receive an unexpected executable file?", "Double-click to open it", "Don't run it - verify its origin and, if needed, analyze it in a sandbox", "Forward it to coworkers to test", "Rename it and run it anyway", "b", "Verification before execution prevents accidental infection."),
    ],

    "Responding to a Server Compromise": [
        ("What is the correct FIRST step after identifying a compromise?", "Erase all logs", "Contain the affected system", "Post about it publicly", "Ignore it if it's minor", "b", "Containment prevents the incident from spreading before eradication and recovery."),
        ("What are the standard phases of incident response (NIST-style)?", "Detect, Ignore, Repeat", "Identify, Contain, Eradicate, Recover, Lessons Learned", "Backup, Encrypt, Delete", "Scan, Patch, Reboot only", "b", "This lifecycle structures an effective, repeatable IR process."),
        ("Why should you avoid immediately wiping a compromised server before investigation?", "It saves time", "It destroys evidence needed to understand and learn from the incident", "It's always required by law", "It's the fastest fix", "b", "Premature wiping loses forensic evidence about how the attack happened."),
        ("What does 'containment' typically involve?", "Deleting all files immediately", "Isolating the affected system from the network to stop further spread", "Publicly announcing the breach", "Ignoring the issue until Monday", "b", "Isolation prevents the incident from spreading to other systems."),
        ("What does 'eradication' mean in incident response?", "Restoring from backup only", "Removing the malware/attacker access and root cause from the system", "Notifying customers", "Changing the company logo", "b", "Eradication ensures the actual threat is fully removed, not just contained."),
        ("What does the 'recovery' phase involve?", "Deleting all data permanently", "Restoring systems to normal operation from clean, verified backups", "Ignoring the incident going forward", "Firing the IT team", "b", "Recovery safely returns systems to production after eradication."),
        ("Why is a 'lessons learned' review important after an incident?", "It's optional busywork", "It identifies gaps and improves defenses/processes to prevent recurrence", "It assigns blame publicly", "It replaces the need for backups", "b", "Post-incident reviews turn an incident into stronger future defenses."),
        ("Who should typically be part of an incident response team?", "Only the CEO", "IT/security staff, legal, communications, and management as appropriate", "Only external vendors", "No one - it handles itself", "b", "Effective IR needs cross-functional coordination, not just technical staff."),
        ("What is an 'incident response plan' (IRP)?", "A marketing document", "A predefined, documented process for detecting and responding to incidents", "A firewall configuration file", "A type of antivirus", "b", "An IRP ensures a fast, coordinated response instead of improvising under pressure."),
        ("Why is clear internal/external communication important during an incident?", "It's not important", "It ensures accurate information flow and avoids panic or misinformation", "It should be avoided entirely", "It only matters after the incident closes", "b", "Good communication keeps stakeholders informed and coordinated."),
        ("What is a 'chain of custody' in incident response?", "A firewall rule chain", "Documented handling of evidence to preserve its integrity for investigation/legal use", "A password policy", "A network topology diagram", "b", "Chain of custody ensures evidence remains admissible and trustworthy."),
        ("Why should compromised credentials be reset as part of eradication?", "It's not necessary", "Attackers may retain access via stolen credentials even after malware removal", "It slows down recovery unnecessarily", "It's only needed for admin accounts", "b", "Credential reset closes an access path attackers may still hold."),
        ("What's a good reason to take a forensic image (disk snapshot) of a compromised system?", "To save disk space", "To preserve evidence for analysis without altering the original system", "To speed up the server", "To automatically fix the vulnerability", "b", "Imaging preserves state for investigation while restoring the live system."),
        ("Why is it risky to skip identifying the root cause before recovery?", "It saves significant time always", "The same vulnerability could be exploited again after recovery", "Root cause is never important", "It has no bearing on future incidents", "b", "Without fixing the root cause, the same attack can simply repeat."),
        ("What is a 'tabletop exercise' in incident response preparation?", "A physical fitness test", "A simulated discussion-based walkthrough of a hypothetical incident to test readiness", "A firewall configuration tool", "A type of malware", "b", "Tabletop exercises build team readiness without a real incident."),
        ("Why should you verify backups BEFORE an incident occurs, not during one?", "Backups are never needed", "Untested backups may be corrupted or incomplete when you need them most", "Verification during an incident is faster", "It's purely a compliance formality", "b", "Backup integrity should be confirmed ahead of time, not assumed."),
        ("What does 'scope of compromise' refer to?", "The physical size of the server room", "Understanding exactly which systems/data were affected by the incident", "The company's annual security budget", "The firewall's rule count", "b", "Accurately scoping the incident guides containment and recovery efforts."),
        ("Why might you preserve logs from before the detected compromise date?", "Old logs are always irrelevant", "Attackers often have a foothold well before detection; earlier logs reveal the true timeline", "Logs older than a day are useless", "It's only needed for billing", "b", "Initial access frequently predates the moment an incident is noticed."),
        ("What is the purpose of notifying affected customers/regulators when required?", "To avoid all responsibility", "Legal/regulatory compliance and maintaining trust through transparency", "It's never actually required", "To generate more sales", "b", "Breach notification is often legally mandated and builds trust."),
        ("Which best summarizes a mature incident response culture?", "Blame individuals and move on quickly", "Treat incidents as learning opportunities to continuously strengthen defenses", "Avoid documenting anything to reduce liability", "Respond only if the media finds out", "b", "A learning-focused culture improves resilience over time."),
    ],

    "Secure Coding Fundamentals": [
        ("Which practice prevents SQL injection?", "String concatenation of user input", "Parameterized queries", "Disabling logging", "Using shorter variable names", "b", "Parameterized queries separate code from data, preventing injection."),
        ("What is Cross-Site Scripting (XSS)?", "A database optimization technique", "Injecting malicious scripts into web pages viewed by other users", "A firewall configuration", "A type of encryption", "b", "XSS lets attackers run scripts in victims' browsers via unsanitized input."),
        ("What is the best defense against XSS?", "Trusting all user input", "Properly escaping/encoding output rendered in HTML", "Disabling HTTPS", "Using longer variable names", "b", "Escaping output prevents injected scripts from executing."),
        ("Why is hard-coding API keys/secrets in source code risky?", "It improves performance", "Anyone with source access (or a public repo leak) can steal the secret", "It's required for security", "It makes code easier to read only", "b", "Hard-coded secrets are easily exposed via repos, logs, or decompiling."),
        ("What is the safer alternative to hard-coded secrets?", "Storing them in comments", "Environment variables or a dedicated secrets manager", "Storing them in a public README", "Emailing them to the team", "b", "Secrets managers/env vars keep credentials out of source code."),
        ("What is Cross-Site Request Forgery (CSRF)?", "A database backup technique", "Tricking a logged-in user's browser into submitting unwanted requests to a site", "A firewall bypass method", "An encryption algorithm", "b", "CSRF abuses an authenticated session to perform unwanted actions."),
        ("What helps prevent CSRF attacks?", "Disabling all cookies", "Using anti-CSRF tokens tied to the user's session", "Longer passwords", "More frequent backups", "b", "CSRF tokens verify that a request genuinely came from your own site."),
        ("What is 'input validation'?", "Trusting all data from users", "Checking that input conforms to expected format/type/length before processing", "Deleting all user input", "Logging user passwords", "b", "Validation rejects malformed or unexpected input before it's used."),
        ("Why is command injection dangerous?", "It only affects UI styling", "It lets attackers execute arbitrary system commands via unsanitized input", "It slows down the database", "It's purely a cosmetic bug", "b", "Command injection can give attackers full control of the underlying system."),
        ("What is the safer way to run system commands based on user input?", "Concatenate user input directly into a shell command", "Avoid shell execution with user input; use safe APIs/allowlists instead", "Trust the user completely", "Run commands as root always", "b", "Avoiding raw shell concatenation removes the injection vector."),
        ("What does 'principle of least privilege' mean for application code?", "Run everything as admin/root for convenience", "Code and services should run with only the permissions they actually need", "Give all users full database access", "Disable all access controls", "b", "Minimal permissions limit the damage from a compromised component."),
        ("Why should error messages avoid revealing internal details (stack traces, DB structure) to users?", "It's more helpful to users", "It can give attackers valuable information about the system's internals", "It has no security impact", "It's required for accessibility", "b", "Detailed errors can leak architecture details useful to attackers."),
        ("What is 'insecure deserialization'?", "Compressing data safely", "Processing untrusted serialized data in a way that lets attackers execute code or tamper with logic", "A type of firewall rule", "A password hashing method", "b", "Deserializing untrusted data can lead to remote code execution."),
        ("Why is HTTPS important for a web application handling logins?", "It makes pages load faster", "It encrypts traffic, protecting credentials from interception", "It's only needed for e-commerce", "It replaces the need for password hashing", "b", "HTTPS prevents credentials from being intercepted in transit."),
        ("What is the purpose of hashing passwords before storing them?", "To make them load faster", "So that even if the database is breached, plaintext passwords aren't exposed", "To make passwords shorter", "To allow easy password recovery", "b", "Hashing (with salt) protects passwords even in a database breach."),
        ("What is a security code review primarily meant to catch?", "Only formatting/style issues", "Vulnerabilities and insecure patterns before code reaches production", "Only performance issues", "Only typos in comments", "b", "Code review is a key line of defense for catching security flaws early."),
        ("Why should you keep third-party libraries/dependencies updated?", "Newer versions are always faster", "Outdated dependencies often contain known, exploitable vulnerabilities", "It's purely a style preference", "It has no security relevance", "b", "Many breaches exploit known vulnerabilities in outdated dependencies."),
        ("What is 'broken access control'?", "A firewall hardware failure", "When users can access data/functions they shouldn't be authorized for", "A type of encryption failure only", "A network cable issue", "b", "Broken access control lets users bypass intended permission boundaries."),
        ("Why is rate limiting useful on login endpoints?", "It improves page load speed", "It slows down brute-force/credential-stuffing attempts", "It's required for HTTPS to work", "It has no security benefit", "b", "Rate limiting makes automated password-guessing attacks impractical."),
        ("What is the benefit of using well-tested security libraries/frameworks instead of writing custom crypto?", "Custom crypto is always better", "Established libraries are vetted and avoid common implementation mistakes", "It's slower but safer", "There is no difference", "b", "'Don't roll your own crypto' - vetted libraries avoid subtle flaws."),
    ],

    "OWASP Top 10 Overview": [
        ("What is the OWASP Top 10?", "A list of the top 10 programming languages", "A regularly updated list of the most critical web application security risks", "A firewall vendor ranking", "A list of antivirus products", "b", "It's the industry-standard awareness list for web app security risks."),
        ("Which OWASP category covers SQL injection and command injection?", "Broken Access Control", "Injection", "Security Misconfiguration", "Cryptographic Failures", "b", "Injection flaws occur when untrusted data is sent to an interpreter."),
        ("What does 'Broken Access Control' refer to?", "Weak encryption algorithms", "Users acting outside their intended permissions", "Outdated software libraries", "Poor logging practices", "b", "It covers failures that let users access unauthorized data/functions."),
        ("What does 'Cryptographic Failures' cover?", "Slow network speeds", "Weak or missing encryption exposing sensitive data", "Outdated documentation", "Poor UI design", "b", "This covers exposure of sensitive data due to weak/missing crypto."),
        ("What is 'Security Misconfiguration'?", "A perfectly hardened default setup", "Insecure default settings, unnecessary features enabled, or missing hardening", "A type of encryption", "A password policy", "b", "Misconfigurations (default passwords, verbose errors) are a common risk."),
        ("What does 'Vulnerable and Outdated Components' warn about?", "Using the newest libraries always", "Using components/libraries with known unpatched vulnerabilities", "Writing too much code", "Using open-source software at all", "b", "Old, unpatched dependencies are a frequent attack vector."),
        ("What does 'Identification and Authentication Failures' cover?", "Perfect password policies", "Weaknesses in login, session management, and credential handling", "Fast page load times", "Good UI/UX design", "b", "This covers flaws that let attackers compromise identity/sessions."),
        ("What does 'Software and Data Integrity Failures' cover?", "Slow database queries", "Trusting software updates/CI-CD pipelines or data without verifying integrity", "Excessive server uptime", "Too many unit tests", "b", "It covers risks like unsigned updates or insecure deserialization pipelines."),
        ("What does 'Security Logging and Monitoring Failures' lead to?", "Faster incident detection", "Delayed or missed detection of breaches due to insufficient logging/alerting", "Reduced server costs", "Better user experience", "b", "Without good logging, breaches can go undetected for a long time."),
        ("What is Server-Side Request Forgery (SSRF)?", "A client-side rendering bug", "Tricking a server into making unintended requests to internal/external resources", "A CSS styling issue", "A database indexing problem", "b", "SSRF can let attackers reach internal systems via a vulnerable server."),
        ("Why does OWASP update its Top 10 periodically?", "To increase membership fees", "To reflect evolving, real-world application security trends", "It's a fixed list that never changes", "To match programming language releases", "b", "The list evolves as attack techniques and application architectures change."),
        ("Which is an example of 'Insecure Design'?", "A well-threat-modeled checkout flow", "Building a feature without considering abuse cases from the start", "Using HTTPS everywhere", "Hashing all passwords", "b", "Insecure design is a systemic gap, not just an implementation bug."),
        ("Why is input from cookies/headers still considered 'untrusted user input'?", "Browsers always sanitize them", "Attackers can manipulate cookies/headers just like form fields", "Cookies are encrypted by default", "Headers can't be modified by clients", "b", "Any client-controlled data should be validated server-side."),
        ("What is a practical mitigation for 'Vulnerable and Outdated Components'?", "Never update dependencies", "Maintain an inventory and regularly patch/update third-party libraries", "Write all code from scratch", "Disable all logging", "b", "Tracking and patching dependencies closes known vulnerability windows."),
        ("Why is 'defense in depth' relevant across many OWASP Top 10 categories?", "One control is always enough", "Multiple layered controls reduce the impact if a single control fails", "It only applies to firewalls", "It increases cost with no benefit", "b", "Layered defenses limit damage when any single safeguard fails."),
        ("What is a good practice against Injection flaws beyond parameterized queries?", "Trusting all input by default", "Validating and sanitizing all untrusted input server-side", "Removing all logging", "Disabling HTTPS", "b", "Server-side validation is essential since client-side checks can be bypassed."),
        ("What's a common cause of Security Misconfiguration in cloud environments?", "Overly restrictive permissions", "Publicly exposed storage buckets or default credentials left unchanged", "Too much encryption", "Excessive monitoring", "b", "Default/public cloud settings left unchanged are a frequent breach cause."),
        ("Why should verbose stack traces be disabled in production?", "They improve performance", "They can leak internal implementation details useful to attackers", "Users find them helpful", "It's a cosmetic choice only", "b", "Detailed errors in production leak information that aids attackers."),
        ("What is the value of automated dependency scanning tools?", "They replace the need for code review entirely", "They flag known-vulnerable libraries early in development", "They only work on frontend code", "They eliminate the need for testing", "b", "Automated scanning catches known vulnerable components before deployment."),
        ("Why is the OWASP Top 10 considered an awareness document, not a complete checklist?", "It covers literally every possible vulnerability", "It highlights the most critical, common risk categories, not an exhaustive list", "It's outdated and no longer used", "It only applies to mobile apps", "b", "It's a prioritized starting point, not a substitute for full threat modeling."),
    ],

    "Linux Command Line Essentials": [
        ("Which command lists files in the current directory?", "ls", "dir only", "show", "list", "a", "'ls' is the standard Linux command to list directory contents."),
        ("Which command changes the current directory?", "cd", "chdir only", "move", "goto", "a", "'cd' (change directory) navigates the filesystem."),
        ("What does 'pwd' print?", "The current password", "The current working directory path", "A list of users", "Disk usage", "b", "'pwd' stands for print working directory."),
        ("Which command creates a new empty directory?", "mkdir", "newdir", "touch -d", "makefolder", "a", "'mkdir' creates a new directory."),
        ("Which command removes a file?", "delete", "rm", "erase", "clear", "b", "'rm' removes files (and with -r, directories)."),
        ("What does 'sudo' allow a user to do?", "Compress files faster", "Run a command with elevated (administrator/root) privileges", "Change the terminal color", "Connect to Wi-Fi", "b", "'sudo' temporarily grants superuser privileges for a command."),
        ("What is the root user in Linux?", "A regular limited user", "The superuser account with full administrative privileges", "A guest account", "A network service", "b", "Root has unrestricted access to the entire system."),
        ("Which command displays the contents of a text file?", "cat", "run", "open", "start", "a", "'cat' concatenates and prints file contents to the terminal."),
        ("What does the pipe symbol '|' do in a Linux command?", "Ends the command", "Sends the output of one command as input to another", "Comments out the line", "Deletes the previous command", "b", "Pipes chain commands together, passing output as input."),
        ("Which command searches for text patterns within files?", "grep", "search", "locate-text", "scan", "a", "'grep' searches file content for matching patterns."),
        ("What does 'chmod' do?", "Changes file ownership", "Changes file/directory permissions", "Compresses a file", "Renames a file", "b", "'chmod' modifies read/write/execute permissions."),
        ("What does 'chown' do?", "Changes file permissions", "Changes the owner (and group) of a file", "Compresses files", "Displays disk usage", "b", "'chown' reassigns file/directory ownership."),
        ("What does the command 'top' (or 'htop') show?", "A list of installed applications", "Real-time running processes and system resource usage", "A file's contents", "Network configuration only", "b", "'top'/'htop' monitor live CPU, memory, and process activity."),
        ("Which command copies a file?", "cp", "copy", "dup", "clone", "a", "'cp' copies files or directories."),
        ("Which command moves or renames a file?", "mv", "rename", "relocate", "shift", "a", "'mv' both moves and renames files/directories."),
        ("What does 'man <command>' do?", "Deletes a command", "Opens the manual/help page for that command", "Runs the command as admin", "Lists all users", "b", "'man' displays documentation for commands."),
        ("What is a shell script typically used for?", "Editing images", "Automating a sequence of command-line tasks", "Managing a database GUI", "Designing web pages", "b", "Shell scripts automate repetitive command-line workflows."),
        ("What does the '~' symbol represent in a Linux path?", "The root directory", "The current user's home directory", "A temporary file", "The system logs folder", "b", "'~' is shorthand for the logged-in user's home directory."),
        ("Which command shows disk space usage?", "df", "disk", "space", "usage", "a", "'df' displays available/used disk space."),
        ("Why is understanding file permissions (read/write/execute) important for security?", "It's purely cosmetic", "It controls who can view, modify, or run files, limiting unauthorized access", "It only affects color-coding in the terminal", "It has no security relevance", "b", "Correct permissions prevent unauthorized access or execution of files."),
    ],

    "How Networks Communicate": [
        ("What does the OSI model describe?", "A single programming language", "A conceptual framework of 7 layers describing how network communication works", "A type of firewall", "A password policy", "b", "The OSI model standardizes how different networking functions interact."),
        ("Which OSI layer is primarily responsible for routing between networks?", "Physical layer", "Network layer", "Presentation layer", "Session layer", "b", "The Network layer (Layer 3) handles logical addressing and routing (IP)."),
        ("What is an IP address used for?", "Encrypting traffic", "Uniquely identifying a device on a network for communication", "Compressing files", "Managing user passwords", "b", "IP addresses let devices locate and communicate with each other."),
        ("What does DNS do?", "Encrypts web traffic", "Translates human-readable domain names into IP addresses", "Manages firewall rules", "Compresses network packets", "b", "DNS is the internet's 'phone book', mapping names to IPs."),
        ("What is a MAC address?", "A software license key", "A unique hardware identifier assigned to a network interface", "A type of firewall rule", "An email address format", "b", "MAC addresses uniquely identify network interface hardware."),
        ("What is the difference between TCP and UDP?", "They are identical protocols", "TCP is connection-oriented and reliable; UDP is connectionless and faster but unreliable", "UDP is always more secure", "TCP cannot be used for web traffic", "b", "TCP guarantees delivery/order; UDP prioritizes speed over reliability."),
        ("What is a subnet mask used for?", "Encrypting IP addresses", "Defining which portion of an IP address identifies the network vs the host", "Blocking malware", "Managing DNS records", "b", "Subnet masks split an IP address into network and host portions."),
        ("What does DHCP do?", "Encrypts network traffic", "Automatically assigns IP addresses to devices on a network", "Filters spam email", "Manages firewall logs", "b", "DHCP simplifies network administration by auto-assigning IPs."),
        ("What is a router's primary function?", "Store files", "Forward data packets between different networks", "Run antivirus scans", "Manage user passwords", "b", "Routers direct traffic between distinct networks (e.g. LAN to internet)."),
        ("What is a switch primarily used for?", "Connecting devices within the same local network and forwarding traffic based on MAC addresses", "Encrypting internet traffic", "Assigning domain names", "Blocking phishing emails", "a", "Switches connect devices within a LAN, forwarding frames by MAC address."),
        ("What does 'latency' measure in networking?", "The amount of data transferred", "The delay/time it takes data to travel from source to destination", "The number of connected devices", "The strength of Wi-Fi signal only", "b", "Latency is the time delay in data transmission."),
        ("What is 'bandwidth'?", "The delay in a connection", "The maximum data transfer capacity of a network connection", "A type of firewall rule", "A DNS record type", "b", "Bandwidth measures how much data can be transferred per unit time."),
        ("What is a VPN primarily used for?", "Speeding up a local network", "Creating an encrypted tunnel for secure communication over an untrusted network", "Assigning MAC addresses", "Managing DNS servers", "b", "VPNs protect traffic confidentiality over public/untrusted networks."),
        ("What is the purpose of a default gateway?", "It stores backup files", "It's the device (usually a router) that forwards traffic destined outside the local network", "It manages Wi-Fi passwords", "It scans for malware", "b", "The default gateway routes traffic leaving the local subnet."),
        ("What does 'packet' refer to in networking?", "A physical network cable", "A formatted unit of data transmitted across a network", "A type of firewall", "A user account", "b", "Data is broken into packets for transmission across networks."),
        ("What is 'ping' commonly used for?", "Encrypting traffic", "Testing connectivity and measuring round-trip time to a host", "Assigning IP addresses", "Managing firewall rules", "b", "Ping sends ICMP echo requests to check if a host is reachable."),
        ("What does 'traceroute' show?", "The physical location of a server", "The path (hops) data takes to reach a destination", "The DNS cache", "The Wi-Fi password", "b", "Traceroute reveals each network hop between source and destination."),
        ("What port does HTTPS traffic typically use?", "80", "443", "21", "25", "b", "Port 443 is the standard for encrypted HTTPS traffic."),
        ("What is a VLAN used for?", "Encrypting all network traffic", "Logically segmenting a physical network into separate broadcast domains", "Assigning domain names", "Managing user passwords", "b", "VLANs isolate traffic logically without needing separate physical networks."),
        ("Why is network segmentation considered a security best practice?", "It slows down all traffic equally", "It limits how far an attacker can move if one segment is compromised", "It removes the need for firewalls", "It has no security benefit", "b", "Segmentation contains breaches, preventing easy lateral movement."),
    ],

    "Introduction to Digital Forensics": [
        ("What is digital forensics?", "Writing new software", "The process of collecting, preserving, and analyzing digital evidence", "Designing firewalls", "Managing social media accounts", "b", "Digital forensics investigates digital evidence in a legally sound way."),
        ("Why is 'chain of custody' critical in forensics?", "It's just paperwork with no real purpose", "It documents evidence handling to preserve integrity and admissibility", "It only matters for physical evidence", "It speeds up data recovery", "b", "Broken chain of custody can make evidence inadmissible in court."),
        ("What is a forensic disk image?", "A photo of the server room", "An exact bit-for-bit copy of a storage device used for analysis", "A compressed backup file", "A network diagram", "b", "Imaging preserves original evidence while allowing safe analysis of a copy."),
        ("Why do forensic investigators use write-blockers?", "To speed up copying", "To prevent any modification to original evidence during acquisition", "To encrypt the evidence", "To compress evidence files", "b", "Write-blockers ensure original evidence isn't accidentally altered."),
        ("What is 'metadata' in the context of digital forensics?", "The main content of a file", "Data about data - e.g. creation date, author, modification history", "A type of malware", "A firewall log", "b", "Metadata often reveals valuable clues about a file's history."),
        ("What is volatile data (e.g. RAM) important to capture early in an investigation?", "It's not important at all", "It's lost when a system is powered off, so timing matters", "It never contains useful evidence", "It's identical to disk data", "b", "RAM contents disappear on shutdown, so live capture is time-sensitive."),
        ("What is a hash value used for in forensic evidence handling?", "Encrypting the evidence", "Verifying evidence integrity hasn't changed since acquisition", "Compressing evidence files", "Assigning IP addresses", "b", "Matching hashes prove a copy is identical to the original, unaltered."),
        ("What is 'timeline analysis' in forensics?", "Reviewing financial records only", "Reconstructing the sequence of events based on timestamps and logs", "Designing a network diagram", "Writing firewall rules", "b", "Timelines help investigators understand what happened and when."),
        ("Why might deleted files still be recoverable?", "Deletion always destroys data instantly", "Deletion often just removes the file system's reference; data may remain until overwritten", "Only encrypted files can be deleted", "Recovery is never possible", "b", "Data frequently persists on disk until overwritten by new data."),
        ("What is 'anti-forensics'?", "Techniques used to make forensic investigation easier", "Techniques attackers use to hide, destroy, or obscure evidence of their activity", "A type of firewall", "A backup strategy", "b", "Anti-forensics techniques (e.g. log wiping) hinder investigation."),
        ("Why should investigators document every action taken during an investigation?", "It's not necessary", "To maintain a defensible, transparent, and repeatable process", "It slows down the investigation for no reason", "Only for internal incidents, never external", "b", "Detailed documentation supports credibility and legal admissibility."),
        ("What is 'live forensics'?", "Analyzing a system after it's fully powered off", "Collecting evidence from a system while it's still running", "A type of malware analysis only", "A firewall configuration technique", "b", "Live forensics captures volatile data before shutdown loses it."),
        ("What role do system/application logs play in an investigation?", "They are irrelevant to forensics", "They provide a record of activity useful for reconstructing events", "They only matter for billing", "They replace the need for disk images", "b", "Logs are a key evidence source for reconstructing what happened."),
        ("What is the purpose of a forensic report?", "To assign blame informally", "To clearly document findings, methodology, and conclusions for stakeholders/legal use", "To delete evidence after review", "To advertise security services", "b", "A clear, thorough report supports decision-making and legal proceedings."),
        ("Why is it important to work on a copy of evidence rather than the original?", "Copies are always faster to analyze", "To preserve the original evidence's integrity for verification/legal purposes", "Originals cannot be copied", "It's only a convenience, not a requirement", "b", "Analysis risks altering data, so originals must remain untouched."),
        ("What is 'network forensics'?", "Analyzing only a single computer's disk", "Capturing and analyzing network traffic to investigate an incident", "Designing new network hardware", "Writing firewall rules", "b", "Network forensics reconstructs events from captured traffic/logs."),
        ("Why might file timestamps be considered unreliable evidence on their own?", "Timestamps are always 100% accurate", "They can be manipulated or affected by system clock/time zone issues", "Files never have timestamps", "Timestamps only exist on Linux", "b", "Timestamps can be altered or misleading, so they're corroborated with other evidence."),
        ("What does 'evidence integrity' mean?", "Evidence is emotionally compelling", "Evidence has not been altered from its original state since collection", "Evidence is stored in the cloud", "Evidence is encrypted", "b", "Integrity ensures evidence remains trustworthy and unaltered."),
        ("Why is digital forensics relevant even for organizations without a legal case in mind?", "It's only useful for criminal prosecution", "It helps understand root cause and improve defenses after any incident", "It has no value outside of court cases", "It's purely a compliance checkbox", "b", "Forensic analysis strengthens future defenses regardless of legal action."),
        ("What is the first general principle when responding to a potential digital crime scene?", "Immediately reboot every system", "Preserve the state of evidence and avoid unnecessary changes", "Delete suspicious files right away", "Inform the media first", "b", "Preserving the original state is critical before any analysis begins."),
    ],

    "Proactive Threat Hunting Basics": [
        ("What is 'threat hunting'?", "Waiting passively for alerts to fire", "Proactively searching for signs of hidden threats that evaded existing defenses", "Writing firewall rules only", "Managing user accounts", "b", "Hunting assumes attackers may already be present and searches for evidence."),
        ("What is a 'hypothesis-driven' approach to threat hunting?", "Randomly searching logs with no plan", "Starting from an educated guess about likely attacker behavior, then investigating to confirm/deny it", "Only using automated tools with no human input", "Ignoring threat intelligence", "b", "Hunters form a hypothesis (e.g. 'attackers may be using X technique') and test it."),
        ("What is 'threat intelligence'?", "A firewall feature", "Information about known threats, attacker techniques, and indicators used to inform defense", "A type of antivirus signature only", "A password policy", "b", "Threat intel helps hunters know what patterns/indicators to look for."),
        ("What is an 'Indicator of Compromise' (IOC)?", "A firewall rule", "Evidence (like a malicious IP, hash, or domain) suggesting a system has been breached", "A password strength score", "A network diagram", "b", "IOCs are artifacts that indicate a system may be compromised."),
        ("What does MITRE ATT&CK provide to threat hunters?", "A list of antivirus vendors", "A knowledge base of known attacker tactics and techniques", "A firewall configuration tool", "A password policy template", "b", "ATT&CK catalogs real-world adversary behavior to guide hunting."),
        ("Why is baselining normal behavior important before hunting?", "It's not important", "It helps hunters recognize what's abnormal and worth investigating", "It only matters for firewalls", "It replaces the need for logs", "b", "You can't spot anomalies without knowing what 'normal' looks like."),
        ("What is 'beaconing behavior' that hunters look for?", "A single one-time connection", "Regular, periodic outbound connections that may indicate malware checking in with a C2 server", "A firewall alert type", "A type of antivirus scan", "b", "Beaconing patterns often reveal malware maintaining contact with attackers."),
        ("Why do threat hunters often start with 'assume breach' thinking?", "It's overly paranoid and unhelpful", "It encourages proactively searching rather than waiting for alerts to trigger", "It means giving up on prevention entirely", "It only applies to large enterprises", "b", "Assuming compromise drives proactive searching, catching threats alerts miss."),
        ("What data source is most valuable for detecting lateral movement?", "Marketing analytics", "Authentication and internal network connection logs", "Website uptime reports", "Employee satisfaction surveys", "b", "Auth and internal connection logs reveal attackers moving between systems."),
        ("What is a 'false positive' in threat hunting?", "A confirmed real threat", "An alert or finding that turns out not to be malicious after investigation", "A type of malware", "A firewall rule", "b", "Distinguishing false positives from real threats is a core hunting skill."),
        ("Why is it useful to hunt for unusual parent-child process relationships (e.g. Word spawning PowerShell)?", "It's never useful", "Such patterns often indicate malicious macro/script execution", "It only matters for mobile devices", "It's purely a performance metric", "b", "Unexpected process chains are a common sign of exploitation."),
        ("What role does automation play in threat hunting?", "It fully replaces human analysts", "It helps surface anomalies and process large data volumes so analysts can focus on investigation", "It has no role at all", "It only applies to firewalls", "b", "Automation scales data processing; humans apply judgment and context."),
        ("Why do hunters look for unusual login times/locations?", "It's irrelevant to security", "Access outside normal patterns (e.g. odd hours, new countries) can indicate compromised credentials", "It's only useful for HR purposes", "It replaces the need for MFA", "b", "Anomalous access patterns often reveal account takeover."),
        ("What is the benefit of documenting and sharing hunt findings, even negative results?", "There's no benefit to negative results", "It refines future hunts and builds institutional knowledge over time", "It wastes analyst time", "It's only useful for marketing", "b", "Even 'no threat found' results improve future hunting hypotheses."),
        ("What is 'living off the land' (LOTL) in attacker techniques?", "Attackers only using custom malware", "Attackers abusing legitimate, built-in system tools to avoid detection", "A firewall configuration approach", "A type of encryption", "b", "LOTL techniques blend in with normal admin activity, evading detection."),
        ("Why is threat hunting considered complementary to (not a replacement for) automated detection?", "Automated detection catches everything already", "Hunting finds sophisticated threats that evade signature/rule-based detection", "Hunting is slower and provides no unique value", "They serve identical purposes", "b", "Hunting catches novel/stealthy threats automated tools might miss."),
        ("What is a good outcome of a successful threat hunt, even without finding an active threat?", "Nothing of value is produced", "Improved detection rules and closed visibility gaps for the future", "A reason to reduce security monitoring", "A reason to disable logging", "b", "Hunts often surface visibility gaps that get turned into new detections."),
        ("Why might hunters focus on privileged/admin account activity specifically?", "Admin accounts are never targeted", "Compromised privileged accounts give attackers the most damaging access", "It's easier to monitor than regular accounts for no real reason", "Privileged accounts don't appear in logs", "b", "High-value accounts are prime targets, so their activity deserves scrutiny."),
        ("What is the purpose of a 'hunt playbook'?", "A firewall configuration file", "A documented, repeatable procedure for conducting a specific type of threat hunt", "A password policy", "A network diagram", "b", "Playbooks make hunts consistent, teachable, and repeatable across a team."),
        ("Why is curiosity considered an important trait for a threat hunter?", "It's not relevant to the job", "Hunting requires questioning assumptions and digging into unusual patterns others might dismiss", "It leads to wasted time only", "Only automated tools need this trait", "b", "Effective hunting often starts with a hunter noticing something 'off'."),
    ],
}


def run():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(open(SCHEMA_PATH, "r", encoding="utf-8").read())
    cur = conn.cursor()

    # ---------------------------------------------------------------
    # 1. Demo users (password for all demo accounts: Passw0rd!)
    # ---------------------------------------------------------------
    demo_password = generate_password_hash("Passw0rd!")
    users = [
        ("Aditi Sharma", "student@securexlab.com", demo_password, "student"),
        ("Rahul Verma", "instructor@securexlab.com", demo_password, "instructor"),
        ("Admin User", "admin@securexlab.com", demo_password, "admin"),
    ]
    cur.executemany(
        "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
        users,
    )

    # ---------------------------------------------------------------
    # 2. Learning paths
    # ---------------------------------------------------------------
    paths = [
        ("Cybersecurity Basics", "Beginner", "Foundational concepts every learner should know."),
        ("Linux Basics", "Beginner", "Get comfortable with the Linux command line."),
        ("Networking Fundamentals", "Beginner", "Understand how data travels across networks."),
        ("Password Security", "Beginner", "Learn to create and evaluate strong passwords."),
        ("Web Security", "Intermediate", "Common web vulnerabilities and secure coding."),
        ("Network Security", "Intermediate", "Defend networks using firewalls and monitoring."),
        ("Email Security", "Intermediate", "Identify and stop phishing and email-borne threats."),
        ("Firewall Basics", "Intermediate", "Configure and test firewall rules."),
        ("Incident Response", "Advanced", "Respond to and contain live security incidents."),
        ("Digital Forensics", "Advanced", "Investigate systems after a security event."),
        ("Malware Analysis", "Advanced", "Recognize and analyze malicious files."),
        ("Threat Hunting", "Advanced", "Proactively search for hidden threats in logs."),
    ]
    cur.executemany("INSERT INTO learning_paths (name, level, description) VALUES (?, ?, ?)", paths)

    path_ids = {row[0]: row[1] for row in cur.execute("SELECT name, id FROM learning_paths")}

    # ---------------------------------------------------------------
    # 3. Courses - every learning path now has at least one course,
    #    each with a real, embeddable YouTube lesson.
    #
    #    >>> TO EDIT NOTES TEXT: it's the 5th value in each tuple below
    #        (after path, title, description, video_url). It's shown
    #        under "2. Read notes" on the course page.
    #    >>> TO EDIT/REPLACE A VIDEO: it's the 4th value (video_url) -
    #        use https://www.youtube.com/embed/VIDEO_ID format.
    # ---------------------------------------------------------------
    # >>> TO ADD A NOTES LINK: the 6th value in each tuple below is notes_url.
    #     Paste any link there - a PDF, Google Doc, Notion page, GitHub gist,
    #     etc. It shows as a "View full notes" button under "2. Read notes"
    #     on the course page. Leave it as "" (empty string) to hide the button.
    courses = [
        ("Cybersecurity Basics", "Introduction to Cybersecurity", "Core concepts: CIA triad, threats, and defence.", YT_CYBER_BASICS, "The CIA triad (Confidentiality, Integrity, Availability) is the foundation of information security. Confidentiality keeps data private, integrity keeps it accurate and untampered, and availability keeps it accessible to those who need it.", "https://www.fortinet.com/resources/cyberglossary/cia-triad"),
        ("Cybersecurity Basics", "Understanding Common Cyber Threats", "A tour of the threats every defender should recognize: malware, ransomware, botnets, and social engineering.", YT_CYBER_BASICS, "Modern attackers use a mix of malware, deception, and automation. Recognizing threat categories - viruses, worms, ransomware, botnets - is the first step to defending against them.", ""),
        ("Password Security", "Building Strong Passwords", "Learn what makes a password strong and how attackers crack weak ones.", YT_CYBER_BASICS, "Strong passwords combine length, unpredictability and uniqueness per account. Password managers and passphrases make strong passwords practical to use every day.", ""),
        ("Email Security", "Spotting Phishing Emails", "Learn to recognize phishing indicators in real email samples.", YT_CYBER_BASICS, "Phishing emails often use urgency, spoofed domains, and requests for sensitive data. Careful inspection of the sender, links, and tone catches most attempts.", ""),
        ("Firewall Basics", "Configuring Your First Firewall", "Practice writing allow/deny rules and test them against traffic.", YT_CYBER_BASICS, "A firewall enforces a set of rules that decide which traffic is allowed through. A 'default deny' policy is the safest starting point for any network.", ""),
        ("Network Security", "Reading Network Traffic Logs", "Identify suspicious connections in simulated network logs.", YT_NETWORKING, "Network logs record every connection; anomalies - unusual ports, destinations, or data volumes - often reveal an active attack in progress.", ""),
        ("Malware Analysis", "Identifying Malicious Files", "Learn static indicators that separate malware from safe files.", YT_CYBER_BASICS, "Malware analysis starts with static indicators: hashes, file type mismatches, missing signatures, and suspicious strings, before ever running a file.", ""),
        ("Incident Response", "Responding to a Server Compromise", "Walk through the correct incident response sequence.", YT_CYBER_BASICS, "The standard IR lifecycle: Preparation, Identification, Containment, Eradication, Recovery, and Lessons Learned - in that order, every time.", ""),
        ("Web Security", "Secure Coding Fundamentals", "Spot insecure code patterns and their safer alternatives.", YT_CYBER_BASICS, "Common vulnerabilities include SQL injection, XSS, hard-coded secrets, and command injection - most are prevented with input validation and parameterized queries.", ""),
        ("Web Security", "OWASP Top 10 Overview", "A practical tour of the ten most critical web application security risks.", YT_CYBER_BASICS, "The OWASP Top 10 is the industry-standard checklist for web app risk: injection, broken access control, cryptographic failures, and more.", ""),
        ("Linux Basics", "Linux Command Line Essentials", "Navigate the filesystem, manage files, and understand permissions from the terminal.", YT_LINUX, "The Linux command line is the fastest way to navigate, inspect, and secure a system: ls, cd, grep, chmod, and sudo form the essential toolkit.", ""),
        ("Networking Fundamentals", "How Networks Communicate", "Understand IP addressing, DNS, TCP/UDP, and how data actually moves.", YT_NETWORKING, "Every network conversation relies on addressing (IP), naming (DNS), and transport (TCP/UDP) working together across the OSI model's layers.", ""),
        ("Digital Forensics", "Introduction to Digital Forensics", "Learn how investigators preserve and analyze digital evidence after an incident.", YT_CYBER_BASICS, "Digital forensics is about preserving evidence integrity - chain of custody, disk imaging, and hashing - so findings hold up to scrutiny.", ""),
        ("Threat Hunting", "Proactive Threat Hunting Basics", "Learn to proactively search for attackers that evaded automated defenses.", YT_CYBER_BASICS, "Threat hunting assumes a breach may already be underway and searches for indicators of compromise using hypotheses, baselines, and threat intelligence.", ""),
    ]
    cur.executemany(
        "INSERT INTO courses (path_id, title, description, video_url, notes, notes_url) VALUES (?, ?, ?, ?, ?, ?)",
        [(path_ids[p], t, d, v, n, nu) for (p, t, d, v, n, nu) in courses],
    )
    course_ids = {row[0]: row[1] for row in cur.execute("SELECT title, id FROM courses")}

    # ---------------------------------------------------------------
    # 4. Labs (linked to the courses that have a matching interactive lab)
    # ---------------------------------------------------------------
    labs = [
        ("Building Strong Passwords", "Password Strength Analyzer", "password_analyzer", "Type a password and get real-time strength feedback."),
        ("Spotting Phishing Emails", "Phishing Detection Challenge", "phishing", "Inspect 10 real-world style emails and flag the phishing ones."),
        ("Configuring Your First Firewall", "Firewall Rule Builder", "firewall", "Write allow/deny rules and see which simulated traffic gets through."),
        ("Reading Network Traffic Logs", "Network Traffic Analysis", "network_traffic", "Scan simulated logs and mark suspicious connections."),
        ("Identifying Malicious Files", "Malware Detection Exercise", "malware", "Inspect sample file metadata and flag malicious files."),
        ("Responding to a Server Compromise", "Incident Response Simulation", "incident_response", "Choose the correct response sequence for a live incident."),
        ("Reading Network Traffic Logs", "Authentication Log Analysis", "log_analysis", "Review login logs and identify brute-force attempts."),
        ("Secure Coding Fundamentals", "Secure Coding Challenge", "secure_coding", "Spot the vulnerability in each code snippet."),
    ]
    cur.executemany(
        "INSERT INTO labs (course_id, title, type, description) VALUES (?, ?, ?, ?)",
        [(course_ids[c], t, ty, d) for (c, t, ty, d) in labs],
    )

    # ---------------------------------------------------------------
    # 5. Quizzes + large (20-question) question banks per course
    # ---------------------------------------------------------------
    for course_title, questions in QUESTION_BANKS.items():
        cur.execute(
            "INSERT INTO quizzes (course_id, title) VALUES (?, ?)",
            (course_ids[course_title], f"{course_title} - Knowledge Check"),
        )
        quiz_id = cur.lastrowid
        cur.executemany(
            "INSERT INTO questions (quiz_id, question, option_a, option_b, option_c, option_d, correct_option, explanation) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [(quiz_id, *q) for q in questions],
        )

    # ---------------------------------------------------------------
    # 6. Sample enrollment + badge for the demo student
    # ---------------------------------------------------------------
    student_id = cur.execute("SELECT id FROM users WHERE email = 'student@securexlab.com'").fetchone()[0]
    cur.execute(
        "INSERT INTO enrollments (user_id, course_id, progress, completed) VALUES (?, ?, ?, ?)",
        (student_id, course_ids["Building Strong Passwords"], 100, 1),
    )
    cur.execute(
        "INSERT INTO enrollments (user_id, course_id, progress, completed) VALUES (?, ?, ?, ?)",
        (student_id, course_ids["Spotting Phishing Emails"], 40, 0),
    )
    cur.execute("INSERT INTO badges (user_id, badge_name) VALUES (?, ?)", (student_id, "First Course Completed"))
    cur.execute("UPDATE users SET points = 150, xp = 320 WHERE id = ?", (student_id,))

    # ---------------------------------------------------------------
    # 7. Load datasets from /dataset (CSV) into the database
    #    --> This is WHERE you add new datasets. Drop a CSV file in
    #        /dataset and add a loader block like the ones below.
    # ---------------------------------------------------------------
    phishing_csv = os.path.join(DATASET_DIR, "phishing_emails.csv")
    with open(phishing_csv, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = [(r["sender"], r["subject"], r["body"], int(r["is_phishing"]), r["red_flags"]) for r in reader]
    cur.executemany(
        "INSERT INTO phishing_samples (sender, subject, body, is_phishing, red_flags) VALUES (?, ?, ?, ?, ?)",
        rows,
    )

    network_csv = os.path.join(DATASET_DIR, "network_logs.csv")
    with open(network_csv, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = [
            (r["timestamp"], r["src_ip"], r["dst_ip"], int(r["port"]), r["protocol"], int(r["bytes"]), int(r["is_suspicious"]))
            for r in reader
        ]
    cur.executemany(
        "INSERT INTO network_logs (timestamp, src_ip, dst_ip, port, protocol, bytes, is_suspicious) VALUES (?, ?, ?, ?, ?, ?, ?)",
        rows,
    )

    conn.commit()
    conn.close()
    total_questions = sum(len(v) for v in QUESTION_BANKS.values())
    print("Database created and seeded successfully at:", DB_PATH)
    print(f"Seeded {len(courses)} courses, {len(QUESTION_BANKS)} quizzes, {total_questions} total questions.")
    print("Demo logins (password for all: Passw0rd!):")
    print("  Student    -> student@securexlab.com")
    print("  Instructor -> instructor@securexlab.com")
    print("  Admin      -> admin@securexlab.com")


if __name__ == "__main__":
    run()