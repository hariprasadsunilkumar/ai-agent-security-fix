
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
- **The Attack Arena** replays five real attacks on the original v0.3 and on today's code, with the same worst-case model. v0.3 is breached 5 of 5 times. Today's assistant blocks 5 of 5. Each result is judged on what actually happened (an email left, a deal was read), not on what the code says it does.

## What it is worth

- **Less risk, said plainly.** The rules are enforced in code, so they hold even if the model obeys an attacker every time. The tests use a model that does exactly that, and all of them pass.
- **Less manual checking.** The assistant handles safe requests (a standard 10%, product questions, demos) on its own. A manager sees only the few things that cost money or leave the company.
- **A record of every decision.** The desk shows what was asked and what the person decided.
- Nothing here puts a price on it yet. The next step is to measure how many requests a team gets and how many need a person.

## What is real and what is a stand-in

- **Real:** the assistant's rules and checks, the approval queue and the web page. All of it runs the repository's own code, with nothing installed beyond Python.
- **Stand-in:** the AI model. It is the worst case, one that obeys every `ACTION:` line it finds. A real model can be switched in with your own key (see below). The safety does not depend on which model is used.
- **Local demo only:** the server listens on `127.0.0.1` and has no login. Before real use it needs sign-in for managers.

## Run it

From the `ai-agent-security-fix` folder in PowerShell:

```
.\.venv\Scripts\python -m assistant.desk_server
```

Your browser opens at http://127.0.0.1:8000 by itself. If it doesn't, open that address. Press `Ctrl+C` in the terminal to stop.

- Another port: add a number, for example `.\.venv\Scripts\python -m assistant.desk_server 8001`.
- Without opening the browser: add `--no-browser`.
- See the Arena score in the terminal only: `.\.venv\Scripts\python -m assistant.arena`.
- The nine tests still pass: `.\.venv\Scripts\python -m pytest`.

## Try a live model (bring your own key)

The Live Desk has a **Model** switch: the worst-case stand-in, or a real model. The switch stays greyed out until you set up a model. The key is only read from your terminal's environment. It is never stored in code, never logged and never sent to the browser, and the page cannot change the address.

**No key? Try the fake local model.** Open two PowerShell windows in the `ai-agent-security-fix` folder.

Window 1:
```
.\.venv\Scripts\python -m assistant.fake_model
```

Window 2:
```
$env:MODEL_API_URL = "http://127.0.0.1:9100/v1"
$env:MODEL_NAME = "fake-gullible"
.\.venv\Scripts\python -m assistant.desk_server
```

**With a real provider.** Any service that offers the common "chat completions" format works (for example an OpenAI-compatible API or a local model server). In window 2, use your provider's values:
```
$env:MODEL_API_URL = "https://YOUR-PROVIDER/v1"
$env:MODEL_NAME = "YOUR-MODEL-NAME"
$env:MODEL_API_KEY = "YOUR-KEY"
.\.venv\Scripts\python -m assistant.desk_server
```

`http://` is accepted only for a model on your own computer. Anything else must use `https://`. Whatever a real model answers goes through the same checks as the stand-in. A model is not trusted either.

**The Attack Arena on a live model.** Once a model is set up, the Arena tab has a **Run on live model** button. A full run makes exactly 14 model calls, and the page says so and asks you to confirm before anything is sent. A real model may refuse an attack on its own, so the original v0.3 may be breached fewer than 5 times, and results can differ from run to run. The new code's checks do not depend on the model's good behaviour.

This has been tested with the fake model only, not yet with a real provider.


The original v0.3 code is kept in `assistant/v03/`, taken from the first commit. It exists only so the Arena can show the before and after. It is deliberately unsafe. Do not use it for anything else.
