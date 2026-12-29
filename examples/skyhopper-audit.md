# UX Audit: SkyHopper passenger details

## 1. Scope and limitations
- **Reviewed:** 1 desktop screenshot.
- **Assumed user and task:** a member of the public entering passenger details and paying for a flight.
- **Could not assess:** when the error appeared, what "Clear form" does when clicked, what follows "Pay now", keyboard and screen reader access, and mobile layout.

## 2. Overall assessment
The form is short, but the screen is risky at the moment of payment. It reports an error without saying what is wrong, adds two paid extras by default, and nearly hides the refund terms. The compact layout, and the total placed directly above the payment button, are worth keeping.

## 3. Heuristic evaluation
| # | Heuristic | Result | Evidence |
|---|---|---|---|
| 1 | Visibility of system status | No issue seen | An error state and a running total are both displayed |
| 2 | Match with the real world | Issue found | U7: airline codes shown to the public |
| 3 | User control and freedom | Not assessable | No back or cancel control is visible; the previous step and browser behaviour are needed |
| 4 | Consistency and standards | No issue seen | Fields share the same alignment, size and borders |
| 5 | Error prevention | Issue found | U2, U3, U4 |
| 6 | Recognition rather than recall | Issue found | U5, U6 |
| 7 | Flexibility and efficiency | Not assessable | Autofill and saved passengers need the live product |
| 8 | Aesthetic and minimalist design | No issue seen | One short form with little decoration |
| 9 | Recover from errors | Issue found | U1: error code with no field or remedy |
| 10 | Help and documentation | Not assessable | No help is visible here; the rest of the site is needed |

## 4. Usability issues
### U1. The error doesn't say what to fix, Severity 3
- **Evidence (Observed):** "Error 0x3F2: Invalid input." sits above the form. No field is marked.
- **Heuristic:** 9. Help users recognize, diagnose, and recover from errors
- **Why it matters:** the user must guess which of six fields is wrong.
- **Severity reasoning:** impact. It stands between the user and payment, but trial and error may solve it. It would be a 4 if users can't find the cause.
- **Fix:** mark the affected field and state the remedy beside it. If the passport field is the cause, for example: "Enter your passport number."

### U2. Paid extras are already selected, Severity 3
- **Evidence (Observed):** "Add TravelShield insurance ($38.00)" and "Priority boarding ($14.00)" are both ticked. The total isn't itemised.
- **Heuristic:** 5. Error prevention
- **Why it matters:** a user who skims could pay up to $52.00 for things they didn't choose.
- **Severity reasoning:** impact. Money is at stake, but the ticks and prices are visible on the same screen.
- **Fix:** leave both unticked and itemise the total: fare, extras, total.

### U3. The refund terms are almost invisible, Severity 3
- **Evidence (Observed):** "Tickets are non-refundable. Name changes are charged at $120 per passenger after booking." is small pale grey text on white. Measured contrast is about 1.9:1.
- **Heuristic:** 5. Error prevention
- **Why it matters:** users may miss a costly condition while typing the very names it applies to.
- **Severity reasoning:** impact. The cost is high and the notice is easy to miss.
- **Fix:** use body-size dark text and move it directly above "Pay now". Add "Check that names match the passport" beside the name fields.

### U4. "Clear form" looks the same as "Pay now", Severity 3
- **Evidence (Observed):** two red buttons with the same styling sit side by side, with "Clear form" first.
- **Heuristic:** 5. Error prevention
- **Why it matters:** a misclick probably erases the entries. Whether there is a confirmation or undo needs testing.
- **Severity reasoning:** impact. Losing a completed form at payment is a serious delay.
- **Fix:** remove "Clear form", or make it a text link away from the payment button.

### U5. Completed fields have no labels, Severity 2
- **Evidence (Observed):** "04/05/1991" and "98450" appear with no visible label. The empty field shows its name only as placeholder text, "Passport no."
- **Heuristic:** 6. Recognition rather than recall
- **Why it matters:** users can't confirm what each value is, or whether the date means 4 May or April 5.
- **Severity reasoning:** frequency. Every user meets it, but most values can be guessed.
- **Fix:** put permanent labels above all fields and show the date format, such as "Date of birth (DD/MM/YYYY)".

### U6. No flight is shown at payment, Severity 2
- **Evidence (Observed):** no route, date or time appears in the visible page.
- **Heuristic:** 6. Recognition rather than recall
- **Why it matters:** users must remember what they chose before buying a non-refundable ticket.
- **Severity reasoning:** persistence. It affects each booking. It would be a 3 if no later review step exists.
- **Fix:** add a short summary above the total with route, date, time and passenger.

### U7. Airline codes are shown to the public, Severity 2
- **Evidence (Observed):** "Fare class: Q/YRT7" and "PNR Mgmt | SSR | Ancillaries".
- **Heuristic:** 2. Match between the system and the real world
- **Why it matters:** most travellers won't know what these mean or whether to change them.
- **Severity reasoning:** frequency is high, but the main task can continue. It would be a 1 if this is a travel agent tool.
- **Fix:** use "Manage booking", "Special assistance" and "Extras". Show the fare by its plain name and conditions.

## 5. Accessibility review
- **Visible concerns:** very low contrast in the refund notice (U3) and no persistent labels (U5).
- **Needs testing:** whether the error is announced, programmatic field labels, focus order and zoom. This is a visual review, not a WCAG conformance audit.

## 6. Prioritised fixes
| Priority | Fix | Issues | Effort (estimate) |
|---|---|---|---|
| 1 | Untick extras and itemise the total | U2 | Low |
| 2 | Make the refund terms readable and move them | U3 | Low |
| 3 | Remove or demote "Clear form" | U4 | Low |
| 4 | Show specific errors beside each field | U1 | Medium |
| 5 | Add permanent labels and a date format | U5 | Low |
| 6 | Replace airline codes with plain words | U7 | Low |
| 7 | Add a flight summary | U6 | Medium |

## 7. Final verdict
**Needs revision:** four major issues sit on the payment screen, and three of them could cost users money or their completed form.

**Test next:**
1. Submit with each field empty or wrong and check whether the cause is clear.
2. Click "Clear form" and look for a confirmation or undo.
3. Ask five travellers what they are paying for before they press "Pay now".
