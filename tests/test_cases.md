# 2-16 Test Cases – Password Vault Prototype

## Test Case Format
Each test case includes: ID, Feature, Preconditions, Steps, Expected Result, Actual Result, Status, Screenshot Reference.

---

## Functional Test Cases

### TC-F-01 – Application starts successfully
- **Feature:** App startup
- **Preconditions:** Docker installed, ports 5000 and 5432 free
- **Steps:** `cd 04_docker && docker compose -f 2-16_docker-compose.yml up -d --build`
- **Expected:** Both containers running, no fatal errors in logs
- **Actual Result:** *(fill after testing)*
- **Status:** *(Passed / Failed)*
- **Screenshot:** screenshots/docker_running.png

---

### TC-F-02 – Main page opens without errors
- **Feature:** Navigation
- **Preconditions:** App running
- **Steps:** Open http://localhost:5000 in browser
- **Expected:** Login page displayed with no errors
- **Actual Result:** *(fill after testing)*
- **Status:** *(Passed / Failed)*
- **Screenshot:** screenshots/login_page.png

---

### TC-F-03 – User can create a new secret
- **Feature:** Secret creation form
- **Preconditions:** Logged in as user@vault.demo
- **Steps:** Go to Secrets → New Secret → fill Title, Category, Secret Value → Submit
- **Expected:** Secret created, redirected to list, success message shown
- **Actual Result:** *(fill after testing)*
- **Status:** *(Passed / Failed)*
- **Screenshot:** screenshots/create_secret.png

---

### TC-F-04 – User can view list of secrets
- **Feature:** Secret list view
- **Preconditions:** Logged in, at least one secret exists
- **Steps:** Click "Secrets" in navbar
- **Expected:** Table with secrets shown, search/filter controls visible
- **Actual Result:** *(fill after testing)*
- **Status:** *(Passed / Failed)*
- **Screenshot:** screenshots/secrets_list.png

---

### TC-F-05 – User can open secret detail
- **Feature:** Detail page
- **Preconditions:** Logged in, secret exists
- **Steps:** Click secret title in list
- **Expected:** Detail page opens, value is blurred by default, eye button reveals it
- **Actual Result:** *(fill after testing)*
- **Status:** *(Passed / Failed)*
- **Screenshot:** screenshots/secret_detail.png

---

### TC-F-06 – User can edit a secret
- **Feature:** Edit functionality
- **Preconditions:** Logged in as owner or admin
- **Steps:** Open secret → click Edit → change title → Save
- **Expected:** Updated title shown, updated_at refreshed
- **Actual Result:** *(fill after testing)*
- **Status:** *(Passed / Failed)*
- **Screenshot:** screenshots/edit_secret.png

---

### TC-F-07 – User can archive a secret
- **Feature:** Archive functionality
- **Preconditions:** Logged in, active secret exists
- **Steps:** Open secret → click Archive → confirm
- **Expected:** Secret status changes to "archived", info flash shown
- **Actual Result:** *(fill after testing)*
- **Status:** *(Passed / Failed)*
- **Screenshot:** screenshots/archive_secret.png

---

### TC-F-08 – Required fields are validated
- **Feature:** Form validation
- **Preconditions:** Logged in
- **Steps:** Go to New Secret → submit empty form
- **Expected:** Error messages shown for each required field, no record created
- **Actual Result:** *(fill after testing)*
- **Status:** *(Passed / Failed)*
- **Screenshot:** screenshots/validation_errors.png

---

### TC-F-09 – Invalid data is rejected
- **Feature:** Input validation
- **Preconditions:** Logged in
- **Steps:** Enter title longer than 120 chars → submit
- **Expected:** Validation error shown, form reloaded with error message
- **Actual Result:** *(fill after testing)*
- **Status:** *(Passed / Failed)*
- **Screenshot:** screenshots/invalid_data.png

---

### TC-F-10 – Search/filtering works
- **Feature:** Filtering
- **Preconditions:** Multiple secrets exist
- **Steps:** Enter search term in filter box → click Filter
- **Expected:** Only matching secrets shown, others hidden
- **Actual Result:** *(fill after testing)*
- **Status:** *(Passed / Failed)*
- **Screenshot:** screenshots/search_filter.png

---

## Technical Test Cases

### TC-T-01 – Docker containers start successfully
- **Steps:** `docker compose -f 2-16_docker-compose.yml up -d --build && docker compose ps`
- **Expected:** vault_app and vault_db both show "running"
- **Status:** *(Passed / Failed)*

### TC-T-02 – Database connection works
- **Steps:** Check app logs for "Database ready." message
- **Expected:** No connection errors in logs
- **Status:** *(Passed / Failed)*

### TC-T-03 – Schema is created automatically
- **Steps:** Connect to DB: `docker exec -it vault_db psql -U vaultuser -d vaultdb -c "\dt"`
- **Expected:** Tables users, secrets, audit_logs visible
- **Status:** *(Passed / Failed)*

### TC-T-04 – Seed data is loaded
- **Steps:** Log in with admin@vault.demo / admin123
- **Expected:** Dashboard shows demo secrets, login succeeds
- **Status:** *(Passed / Failed)*

### TC-T-05 – Data persists after restart
- **Steps:** Create a secret → `docker compose down` → `docker compose up -d` → check secret
- **Expected:** Secret still exists (volume persists data)
- **Status:** *(Passed / Failed)*

---

## Security Test Cases

### TC-S-01 – No real secrets in GitHub
- **Steps:** Review all committed files for passwords/tokens
- **Expected:** Only demo placeholder values, .env not committed
- **Status:** *(Passed / Failed)*

### TC-S-02 – User input is validated
- **Steps:** Submit empty/oversized forms
- **Expected:** Server-side validation rejects bad input
- **Status:** *(Passed / Failed)*

### TC-S-03 – Errors don't expose stack traces
- **Steps:** Trigger an error (access nonexistent secret URL)
- **Expected:** Flash message shown, no raw Python traceback visible
- **Status:** *(Passed / Failed)*

### TC-S-04 – Role access is enforced
- **Steps:** Log in as guest@vault.demo → try to access /admin/users
- **Expected:** "Access denied" flash, redirected to dashboard
- **Status:** *(Passed / Failed)*
