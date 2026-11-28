# Small contractor research

A list of 200 small contractors in Alabama, Georgia and Tennessee that are registered to sell to the federal government but have won few or no federal contracts. I built it in October 2026 from free public records.

This is my own research sample. Nobody was contacted and it is not client work.

## The question

Plenty of small trade businesses go through the paperwork to register as federal contractors and then never win anything. I wanted to see whether free public records alone could find those businesses close to home, without buying a lead list.

## What I found

From the public SBA search I took active registrants in eight trades, then looked up each one's federal contract history on USAspending.gov.

| | Alabama | Georgia | Tennessee | Total |
| --- | ---: | ---: | ---: | ---: |
| Businesses on the list | 67 | 66 | 67 | 200 |

| Federal prime contracts on record | Businesses |
| --- | ---: |
| None | 190 |
| One to three | 10 |

| Trade | Businesses |
| --- | ---: |
| Electrical and low voltage | 29 |
| Janitorial | 29 |
| HVAC and plumbing | 28 |
| IT systems design | 28 |
| Construction and renovation | 27 |
| Other IT services | 27 |
| Landscaping | 18 |
| Security systems | 14 |

The list was picked to favor businesses with no contracts, so the 190 is not a rate for the whole region. What it does show is that the pool is deep: in Alabama alone the SBA search returns about 6,900 active registrants, and roughly 800 of them are small businesses in these eight trades.

## How it works

`find_contractors.py` does the same steps in one file:

1. **Search the SBA Small Business Search** for every active registrant in a state.
2. **Keep the ones that fit**: located in that state, registration marked active, and listed as small in one of the eight target trades.
3. **Remove duplicates** by the business's federal ID (UEI), not by name.
4. **Look up each business on USAspending.gov** and count its federal prime contracts.
5. **Keep those with three or fewer** and write them to a spreadsheet with a link to each public SBA profile.

The rules I held it to:

- **An unfinished lookup is never counted as zero.** If USAspending does not return a complete answer, the business is left out and reported as incomplete.
- **Official sources only.** No paid lists, no logins, no scraped directories.
- **No contact details in the output.** Each row links to the public SBA profile, where the business chose what to publish.
- **Unknown stays unknown.** In the full working file, anything I could not confirm is marked UNKNOWN instead of filled in.

In the original run I also re-read all 200 SBA profiles one at a time to confirm each ID and active status matched, and kept the saved responses as evidence.

## Run it yourself

```sh
pip install -r requirements.txt
python3 find_contractors.py AL --max 20
```

That checks the first 20 matching Alabama businesses and writes `contractors.csv`. `sample-output.csv` shows what the result looks like.

## How I built it

I use AI agents for this kind of work. I set the question, the trades, the three states and the rules above. The agents found the public sources, wrote the first version of the lookups and saved the evidence. I reviewed the results and rewrote the method into the single readable file here.

## Limits

- Records are a snapshot from October 21, 2026. Registrations lapse and new awards post all the time.
- "Small" is what each business reported for its trade in federal records. I did not verify it.
- The SBA search is a public web tool without a published API contract, so its format can change.
- Zero federal contracts says nothing about how good or busy a business is. Most small contractors never sell to the government at all.
