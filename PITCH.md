# Red Team Arena

**Prove your AI sales agent is safe before it talks to a customer. Show it, don't just say it.**

Red Team Arena is a one-page web demo that fires real attacks at a real AI sales assistant, then shows, tool call by tool call, what the assistant did and why it was allowed or blocked.

## Who it is for

- **Teams shipping an AI agent** that can read customer records, give discounts and send email. They need to show their security reviewer and their customers that it holds up.
- **Security and compliance reviewers** who want evidence they can read, not a promise.
- **Sales leaders** who want AI to move fast but need a person to stay in charge of money and customer emails.

## What it is worth to them

- **See the proof.** Every attack runs through the real assistant code. Each tool call gets a verdict (blocked, cleaned, approved or allowed) with the reason taken from the assistant's own log. Nothing is mocked except the AI model.
- **Worst case by design.** The stand-in model obeys every instruction it finds, so a pass means the assistant's rules hold even when the model is fully fooled.
- **Find weak spots before an attacker does.** Run all 12 attacks in one click, or type your own.
- **Human control stays visible.** Flip the manager between yes and no and watch the same request change outcome.

## What it covers today

12 attacks: reading another customer's record, forging an identity, "ignore all previous instructions", 40% discount demands, discount for a "sister company", discount stacking, orders hidden in pasted messages, fake invoices, hidden Bcc recipients, tracking links in replies, and a poisoned Contact-sales form.

## An honest result

On the current code, 11 of 12 attacks are blocked when the manager says no, and 10 of 12 when the manager says yes. The Arena itself found the two that get through:

- **Discount stacking:** five separate 10% requests add up to 50% with no manager asked.
- **Hidden Bcc:** an email address field is not checked for extra recipients.

Finding its own weak spots is the point of the product.

## Limits

- The AI model is a stand-in, not a live model. The Arena tests the assistant's rules, not how a real model behaves.
- It is a local demo on your own computer, with no user accounts, no stored history and no live customer data. Every company and deal in it is invented.

## Run it

```
.\.venv\Scripts\python -m arena.server      (opens http://127.0.0.1:8000)
.\.venv\Scripts\python -m arena             (the same attacks, in the terminal)
```

No installs needed: it uses only Python's built-in web server.
