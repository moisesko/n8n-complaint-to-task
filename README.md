# Complaint to task, in n8n

An n8n workflow that receives a guest complaint, asks a language model which team should handle it and saves a task. When anything fails, a person is alerted.

The file `workflow.json` was checked by a Python test. It has not been run in n8n yet.

## How it works

| Node | What it does |
|---|---|
| Receive complaint | Webhook that receives the reservation code, the room and the message. |
| Check input | Checks the three fields. The room comes from the sender's system, not from the text. |
| Input is valid | Sends a bad request to a person. |
| Ask the model | Calls a model in Ollama on the same computer. |
| Check model answer | Accepts only a known team and a description. |
| Answer is valid | Sends a refused answer to a person. |
| Switch by team | One branch for each team. Anything else goes to a person. |
| Save maintenance task, Save housekeeping task, Save reception task | Add a row to the table of that team. |
| Reply task saved | Answers the webhook. |
| Describe the problem | Collects what was sent and why it failed. |
| Save for a person | Adds a row to the table `needs_person`. If this fails, the alert is still sent. |
| Alert a person | Sends the alert. If this fails, the run stops with an error that n8n lists. |
| Reply needs a person | Answers the webhook. |

It opens one task for each message, and it tries the model once.

## Results

The test checks the file: every node is connected, no output is left open, there are no credentials and every failure path passes through the alert. It has not been run in n8n, so there is no result from real messages.

## Run it

The test needs Python 3.9 or newer and nothing else.

```
python3 make_data.py
python3 test_workflow.py
```

To try the workflow you need n8n and [Ollama](https://ollama.com):

1. `ollama pull qwen3.5:4b`
2. Create four tables in n8n: `tasks_maintenance`, `tasks_housekeeping`, `tasks_reception` (columns reservation, room, what) and `needs_person` (columns reservation, room, message, reason).
3. Import `workflow.json` and select each table in its node.
4. Replace the address in "Alert a person" with your own.
5. Send one of the requests in `sample_complaints.json` to the test address of the webhook.

If n8n runs in a container, `localhost` in "Ask the model" has to be changed to the address of the computer that runs Ollama.

## Who did what

I chose the problem, set the rules and decided how to check the result. The Python was written with AI coding tools.
