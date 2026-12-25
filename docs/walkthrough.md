# Demonstration and submission notes

## Three lines for the project form

Relay helps customers rescue failed COD deliveries in English, Hindi, Hinglish and Tamil through a WhatsApp-style web chat.
A local intent classifier, FastAPI, React and SQLite power confirmation, PIN checks, retry-safe TMS updates and human takeover.
Next I would connect a consented messaging channel and courier delivery scans to measure actual RTO reduction against a holdout.

## Five-minute walkthrough

1. Open the inbox. Select an unresolved case and open customer chat in a second window. Point out the timeline and the difference between a synthetic case and a sandbox write.
2. Ask for an available day in the next three days and give a slot. Change the slot before confirming. Confirm once. Show the timeline and how metrics change.
3. Create an address case. Send “Flat 12, Lake Road, near Central Park, PIN 999999” and then “560038”. Confirm only after the corrected address appears.
4. Create a COD case. Try “Give me a discount”, then “Can I pay online?” and “Yes”. Explain that the TMS owns payment links.
5. Take over another case. Reply from the operator composer. Send STOP from the customer view and show that sending is disabled.
6. Show brand settings and the cost assumptions in Analytics. Run the replay harness with the local pilot file. Separate sample performance from hidden tests and real-world results.

## If a courier reports a wrong reschedule

“I will pause automated reschedules for the affected brand, identify the AWB and ask dispatch to hold the incorrect run. I will compare the customer confirmation, date in IST, idempotency key and shipment timeline before requesting a correction. I will check with the customer through the authorized channel and have the desk confirm the corrected booking. I will report how many shipments were affected, add the failure to the regression suite and review the fix with dispatch before resuming.”

## Release checks

The [public source](https://github.com/rishinarvaneni/relay-ndr-rescue) and [live demo](https://relay-ndr-rescue-t67e.onrender.com) are available. Check cold-start behavior before judging. The free instance has ephemeral storage and sleeps while idle. Scheduled live tests and encrypted cache recovery are configured through the judging window. A delayed test can still allow sleep, and the cache can lose data on restart. Review the draft above and the event's AI disclosure rules before submitting. No submission is performed by this project.
