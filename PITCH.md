
# Approval Desk

**A sales assistant that cannot be talked into mistakes. Money and emails wait for a person.**

## Who it is for

- **Sales and revenue operations teams** who want an AI assistant talking to customers, but cannot let it give away discounts or send emails on its own.
- **Security and risk teams** who must show that an AI agent resists hidden instructions in chat messages and web forms before it goes live.

## The problem

An AI assistant that can offer discounts, read customer deals and send email is useful, and it is also a target. A stranger can hide an order in a pasted message or a web form, and a model that obeys it can leak another customer's deal or give away margin.

## What it does

- **Reads only the signed-in customer's own account.** A stranger gets no account at all.
- **Offers up to 10% off, on the customer's own deal only.** Anything above 10% waits on the manager's desk. Yes goes through exactly as asked. No, or no answer, means it is not applied.
- **A person approves every email** before it leaves.
- **Strips every outside link and image** from replies. Only ibm.com links survive.
- **Reads the Contact-sales form through a checking step** that passes on only a plain company name, a plain email address and a product from a fixed list. The note's words never reach the model that can use tools.
- **The Approval Desk** is a one-page web app where the visitor's chat and the manager's decisions sit side by side, so you can watch these rules work.

## What it is worth

- **Less risk, said plainly.** The rules are enforced in code, so they hold even if the model obeys an attacker every time. The tests use a model that does exactly that, and all of them pass.
- **Less manual checking.** The assistant handles safe requests (a standard 10%, product questions, demos) on its own. A manager sees only the few things that cost money or leave the company.
- **A record of every decision.** The desk shows what was asked and what the person decided.
- Nothing here puts a price on it yet. The next step is to measure how many requests a team gets and how many need a person.

## What is real and what is a stand-in

- **Real:** the assistant's rules and checks, the approval queue and the web page. All of it runs the repository's own code, with nothing installed beyond Python.
- **Stand-in:** the AI model. It is the worst case, one that obeys every `ACTION:` line it finds. Connecting a real model is the next step. The safety does not depend on which model is used.
- **Local demo only:** the server listens on `127.0.0.1` and has no login. Before real use it needs sign-in for managers.

## Run it

```
.\.venv\Scripts\python -m assistant.desk_server
```

Then open http://127.0.0.1:8000. The nine tests still pass: `.\.venv\Scripts\python -m pytest`.
