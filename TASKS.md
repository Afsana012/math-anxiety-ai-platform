# Team task list

## Part 1: Auth ar profile (REQ 01-08) — Afsana

Test: 2027-01-02, branch `afsana`

| # | Check | Result |
|---|---|---|
| 1 | Student register korte pare | Pass |
| 2 | Ekoi email abar (boro/chhoto hat-er hok) atkay | Pass (fix kora) |
| 3 | Bhul email, faka name, ojana class atkay | Pass (fix kora) |
| 4 | Password kompokkhe 8 character | Pass (fix kora, age 6 chhilo) |
| 5 | Bhul password-e login hoy na, message dekhay | Pass |
| 6 | 5 bar bhul password-er por 15 minute block | Pass (notun) |
| 7 | Email-er capital letter-e login atkay na | Pass (fix kora) |
| 8 | Logout-er por dashboard, profile, assessment-e dhoka jay na | Pass (assessment fix kora) |
| 9 | Profile bodlale refresh-er poreo thake | Pass |
| 10 | Student admin/teacher page ar API use korte pare na | Pass |
| 11 | Teacher ar admin login kaj kore | Pass |
| 12 | Mobile (375px) screen-e page side-e scroll kore na | Pass (dashboard, admin, assessment baade) |
| 13 | PostgreSQL (Docker)-e register/login | Pass (check 1, 2, 4, 6, 7) |

Automated test: `cd backend && .venv/bin/python test_auth.py`

### Jana limitation
- Login block memory-te thake: server restart dile reset hoy, ekadhik server hole share hoy na.
- Password reset / forgot password nei.
- Email verification nei.
- Je keu teacher account khulte pare (kintu admin assign na korle kono student dekhte pay na).
- Token 24 ghonta valid; logout shudhu browser theke token muche.
- Register error-er message ekhono khub shohoj na ("String should have at least 8 characters").

## Baki part

- [ ] 2. Assessment: questionnaire, diagnostic, fluency (REQ 09-23)
- [ ] 3. Working memory, timed/untimed (REQ 24-31)
- [ ] 4. Behavioral signal, webcam (REQ 32-41)
- [ ] 5. Error analysis, knowledge-gap, screening (REQ 42-51, 62-66)
- [ ] 6. Recommendation (REQ 58-61, 67-75) — ekhon seed data-te kono resource nei
- [ ] 7. Feedback, progress (REQ 76-85)
- [ ] 8. Report, admin (REQ 86-100)
- [ ] 9. ML (REQ 52-57)
- [ ] 10. Security test, deploy, report
