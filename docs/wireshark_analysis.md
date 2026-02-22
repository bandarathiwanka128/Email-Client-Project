# Wireshark Analysis: SMTP & IMAP Packet Capture Guide

This document explains how to capture and analyse SMTP and IMAP network traffic using Wireshark to understand how this email client communicates with Gmail's servers.

---

## 1. Prerequisites

- **Wireshark** installed: https://www.wireshark.org/download.html
- This email client running on your machine
- Admin/root privileges (required to capture on network interfaces)

---

## 2. Setting Up Wireshark

### 2.1 Start a Capture

1. Open Wireshark
2. Select your active network interface (e.g., `Wi-Fi`, `Ethernet`, `eth0`)
3. Click the blue **shark fin** icon to start capturing

### 2.2 Apply Display Filters

Use these filters in the **Filter bar** at the top:

| Protocol | Filter | Description |
|----------|--------|-------------|
| SMTP     | `tcp.port == 587` | Gmail SMTP with STARTTLS |
| IMAP     | `tcp.port == 993` | Gmail IMAP with SSL |
| TLS      | `tls` | All TLS handshake/encrypted traffic |
| Both     | `tcp.port == 587 or tcp.port == 993` | Both protocols |
| DNS only | `dns` | See hostname lookups for smtp/imap servers |

### 2.3 Capture Filter (before starting)

To capture only relevant traffic from the start (more efficient):
```
port 587 or port 993
```

---

## 3. The TLS Handshake Process

Because Gmail uses TLS, the email payload itself is **encrypted** and not readable in Wireshark. However, the **TLS handshake** packets are visible and informative.

### 3.1 What You Will See

When the app connects to `smtp.gmail.com:587`:

```
[Client]                          [Server: smtp.gmail.com]
   |                                        |
   |--- TCP SYN --------------------------> |  (TCP 3-way handshake)
   |<-- TCP SYN-ACK ----------------------- |
   |--- TCP ACK --------------------------> |
   |                                        |
   |<-- 220 smtp.gmail.com ESMTP ---------- |  (Plain: SMTP greeting)
   |--- EHLO [client hostname] -----------> |  (Plain: EHLO command)
   |<-- 250-smtp.gmail.com (...) ---------- |  (Plain: EHLO response)
   |--- STARTTLS -------------------------> |  (Plain: upgrade request)
   |<-- 220 2.0.0 Ready to start TLS ----- |  (Plain: TLS ready)
   |                                        |
   |--- TLS ClientHello -----------------> |  (TLS handshake begins)
   |<-- TLS ServerHello + Certificate ----- |
   |--- TLS ClientKeyExchange -----------> |
   |<-- TLS Finished ---------------------- |
   |--- TLS Finished -------------------- > |  (Encrypted channel up)
   |                                        |
   |=== All further data is ENCRYPTED ===  |
   |--- AUTH LOGIN (encrypted) ----------> |
   |--- MAIL FROM (encrypted) -----------> |
   |--- RCPT TO (encrypted) -------------> |
   |--- DATA (encrypted) ----------------> |
   |--- QUIT (encrypted) ----------------> |
```

### 3.2 IMAP SSL Connection (port 993)

IMAP uses **implicit TLS** — encryption starts immediately:

```
[Client]                          [Server: imap.gmail.com]
   |                                        |
   |--- TCP SYN --------------------------> |
   |<-- TCP SYN-ACK ----------------------- |
   |--- TCP ACK --------------------------> |
   |                                        |
   |--- TLS ClientHello -----------------> |  (Encrypted from start)
   |<-- TLS ServerHello + Certificate ----- |
   |<-- Certificate Verify ---------------- |
   |--- TLS Finished -------------------- > |
   |<-- TLS Finished ---------------------- |
   |                                        |
   |=== All IMAP commands are ENCRYPTED === |
   |--- LOGIN user pass (encrypted) ------> |
   |--- SELECT INBOX (encrypted) ---------> |
   |--- FETCH 1:20 RFC822 (encrypted) ----> |
   |--- LOGOUT (encrypted) --------------> |
```

### 3.3 TLS Certificate Fields to Examine

In Wireshark, expand a **TLS ServerHello** packet and look for:
- **Common Name (CN)**: `*.gmail.com` or `smtp.gmail.com`
- **Issuer**: Google Trust Services (GTS)
- **Validity**: Not Before / Not After dates
- **Signature Algorithm**: RSA or ECDSA
- **TLS Version**: TLS 1.2 or TLS 1.3

> **Screenshot Placeholder 1**: `[Insert screenshot of Wireshark showing TLS ServerHello with certificate details expanded]`

---

## 4. SMTP Commands Explained

SMTP (RFC 5321) controls how email is sent between servers. The initial exchange (before STARTTLS) is plain text and visible in Wireshark.

### 4.1 Command Reference

| Command | Direction | Purpose | Example |
|---------|-----------|---------|---------|
| `EHLO`  | Client → Server | Identify client, request features | `EHLO mylaptop` |
| `STARTTLS` | Client → Server | Upgrade to TLS | `STARTTLS` |
| `AUTH LOGIN` | Client → Server | Start authentication | `AUTH LOGIN` |
| `MAIL FROM` | Client → Server | Declare sender address | `MAIL FROM:<you@gmail.com>` |
| `RCPT TO` | Client → Server | Declare recipient address | `RCPT TO:<them@example.com>` |
| `DATA` | Client → Server | Start email body transmission | `DATA` |
| `QUIT` | Client → Server | Close the SMTP session | `QUIT` |
| `220` | Server → Client | Service ready | `220 smtp.gmail.com ESMTP` |
| `250` | Server → Client | Requested action OK | `250 OK` |
| `354` | Server → Client | Start mail input | `354 Go ahead` |
| `221` | Server → Client | Service closing | `221 Bye` |

### 4.2 Wireshark SMTP Filter

```
smtp
```

Or to see only the plain-text portion:
```
tcp.port == 587 and !tls
```

### 4.3 Full SMTP Session (Plain-text Part)

The following is visible in Wireshark **before STARTTLS**:

```
S: 220 smtp.gmail.com ESMTP ...
C: EHLO [192.168.1.x]
S: 250-smtp.gmail.com at your service
S: 250-SIZE 35882577
S: 250-8BITMIME
S: 250-STARTTLS
S: 250-ENHANCEDSTATUSCODES
S: 250 SMTPUTF8
C: STARTTLS
S: 220 2.0.0 Ready to start TLS
--- TLS handshake begins here ---
--- All following commands are encrypted ---
```

> **Screenshot Placeholder 2**: `[Insert screenshot of Wireshark showing SMTP EHLO + STARTTLS exchange in follow TCP stream]`

---

## 5. IMAP Commands Explained

IMAP (RFC 3501) controls how email clients access mailboxes on a server. Since Gmail uses port 993 with implicit TLS, all commands are encrypted — but you can observe them by:

1. Running the app locally and using **Wireshark on loopback** (or decrypting with server keys)
2. OR using a test IMAP server without TLS for educational purposes

### 5.1 Command Reference

| Command | Direction | Purpose | Example |
|---------|-----------|---------|---------|
| `LOGIN` | Client → Server | Authenticate user | `A001 LOGIN user@gmail.com apppassword` |
| `SELECT` | Client → Server | Open a mailbox | `A002 SELECT INBOX` |
| `LIST` | Client → Server | List available mailboxes | `A003 LIST "" "*"` |
| `FETCH` | Client → Server | Retrieve message data | `A004 FETCH 1:20 (RFC822)` |
| `SEARCH` | Client → Server | Search for messages | `A005 SEARCH ALL` |
| `STORE` | Client → Server | Change message flags | `A006 STORE 1 +FLAGS (\Seen)` |
| `LOGOUT` | Client → Server | End IMAP session | `A007 LOGOUT` |
| `* OK` | Server → Client | Positive untagged response | `* OK INBOX selected` |
| `* EXISTS` | Server → Client | Number of messages | `* 42 EXISTS` |

### 5.2 Typical IMAP Session Flow

```
C: A001 LOGIN bandarathiwanka128@gmail.com [APP-PASSWORD]
S: A001 OK [CAPABILITY ...] logged in
C: A002 SELECT INBOX
S: * 42 EXISTS
S: * 0 RECENT
S: A002 OK [READ-WRITE] INBOX selected.
C: A003 FETCH 23:42 (RFC822)
S: * 23 FETCH (RFC822 {4096}
S: [raw email bytes]
S: )
...
S: A003 OK FETCH completed.
C: A004 LOGOUT
S: * BYE IMAP4rev1 Server logging out
S: A004 OK LOGOUT completed.
```

> **Screenshot Placeholder 3**: `[Insert screenshot of Wireshark showing IMAP TLS encrypted stream with protocol details]`

---

## 6. Step-by-Step Capture Walkthrough

### Step 1: Open Wireshark and start capture on your network interface

> **Screenshot Placeholder 4**: `[Insert screenshot of Wireshark interface selection screen]`

### Step 2: Apply the filter `tcp.port == 587 or tcp.port == 993`

> **Screenshot Placeholder 5**: `[Insert screenshot of Wireshark with filter applied showing 0 packets before running the app]`

### Step 3: Run the email client and click "Refresh" to fetch inbox

```bash
python main.py
```

### Step 4: Observe packets appearing in Wireshark

You should see:
- **DNS queries** resolving `smtp.gmail.com` and `imap.gmail.com`
- **TCP SYN/SYN-ACK** (3-way handshake to port 993)
- **TLS ClientHello** packets
- **TLS ServerHello** with certificate
- **Application Data** packets (encrypted IMAP traffic)

> **Screenshot Placeholder 6**: `[Insert screenshot of Wireshark showing live capture during inbox refresh with TLS packets]`

### Step 5: Follow a TCP stream

Right-click any packet → **Follow** → **TCP Stream**

This shows the raw byte stream for the connection. You'll see:
- Readable text for the pre-TLS handshake
- Encrypted binary data after TLS is established

> **Screenshot Placeholder 7**: `[Insert screenshot of TCP stream view showing TLS handshake + encrypted payload]`

### Step 6: Send an email and observe SMTP traffic on port 587

Click **Compose**, fill in the form, and click **Send Email**.

Apply filter: `tcp.port == 587`

You should see:
- TCP handshake to port 587
- SMTP EHLO + STARTTLS in plain text
- TLS handshake
- Encrypted AUTH, MAIL FROM, DATA packets

> **Screenshot Placeholder 8**: `[Insert screenshot of Wireshark showing SMTP port 587 traffic during email send]`

---

## 7. Understanding Encryption (Why You Can't Read the Payload)

TLS encrypts all data between the email client and Gmail's servers. This means:

- **Without TLS**: Passwords and email content travel in plain text — anyone on your network can read them.
- **With TLS**: Data is encrypted using symmetric keys established during the TLS handshake. Only the client and server can decrypt it.

### What IS visible in Wireshark with TLS:
- Server certificate (Common Name, Issuer, Validity)
- TLS version (1.2 or 1.3)
- Cipher suites negotiated
- IP addresses and ports
- Packet sizes and timing (metadata)
- DNS queries (server hostnames)

### What is NOT visible:
- Email content
- Passwords / credentials
- Message headers (they're inside the TLS stream)
- Attachment contents

---

## 8. Summary Table

| Feature | SMTP (port 587) | IMAP (port 993) |
|---------|----------------|----------------|
| Purpose | Send emails | Read/manage emails |
| Encryption | STARTTLS (upgrade) | Implicit TLS (from start) |
| Plain-text phase | Yes (before STARTTLS) | No |
| Auth method | AUTH LOGIN/PLAIN | LOGIN command |
| Key commands | EHLO, MAIL FROM, RCPT TO, DATA | SELECT, FETCH, LOGOUT |
| RFC | RFC 5321 | RFC 3501 |

---

## 9. References

- [RFC 5321 - SMTP](https://www.rfc-editor.org/rfc/rfc5321)
- [RFC 3501 - IMAP](https://www.rfc-editor.org/rfc/rfc3501)
- [RFC 8446 - TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446)
- [Wireshark User Guide](https://www.wireshark.org/docs/wsug_html/)
- [Gmail IMAP/SMTP Settings](https://support.google.com/mail/answer/7126229)
