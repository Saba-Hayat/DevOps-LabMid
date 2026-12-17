# Jenkins CI setup — FA23-BAI-064

This setup reuses the existing Flask portal, `tests/test_app.py`, `requirements.txt`, and `receiver.py`. It does not replace the application or its tests.

## Files to copy into the project root

- `Jenkinsfile`
- `Dockerfile.agent`
- `docker-compose.yml`
- `scripts/generate_test_report.py`
- `scripts/send_report.py`

## 1. Start the Controller only

Open PowerShell in the project root and run:

```powershell
docker compose up -d jenkins-controller
docker ps
```

Open `http://localhost:8080` in a browser. To retrieve the first-time unlock password:

```powershell
docker exec fa23-bai-064-jenkins-controller cat /var/jenkins_home/secrets/initialAdminPassword
```

Complete the Jenkins setup wizard and install the suggested plugins. Ensure the **Git**, **Pipeline**, and **Credentials Binding** plugins are installed.

## 2. Set Controller executors to zero

In Jenkins, open **Manage Jenkins → Nodes → Built-In Node → Configure**. Set **Number of executors** to `0`, then save.

## 3. Create the inbound Agent node

Open **Manage Jenkins → Nodes → New Node** and create a permanent agent with these exact settings:

- Name: `fa23-bai-064-linux`
- Remote root directory: `/home/jenkins/agent`
- Labels: `fa23-bai-064-linux`
- Number of executors: `1`
- Usage: only build jobs with label expressions matching this node
- Launch method: launch agent by connecting it to the controller (inbound agent)

Save the node and copy the displayed agent secret. Do not share this secret in chat or commit it to Git.

## 4. Connect the Agent container

In the project root, create a file named `.env` with this one line (replace the placeholder with the secret copied from Jenkins):

```text
JENKINS_AGENT_SECRET=PASTE_THE_JENKINS_AGENT_SECRET_HERE
```

The project's existing `.gitignore` already ignores `.env`. Build and start the Agent:

```powershell
docker compose build jenkins-agent
docker compose up -d jenkins-agent
docker ps
docker logs --tail 50 fa23-bai-064-jenkins-agent
```

Return to **Manage Jenkins → Nodes** and confirm `fa23-bai-064-linux` is online. The Agent runs separately from the Controller and has its own persistent workspace volume.

## 5. Add the report token as a Jenkins credential

The local `receiver.py` requires the same `REPORT_TOKEN` value that was set in the PowerShell terminal where the receiver is running.

In Jenkins, open **Manage Jenkins → Credentials → System → Global credentials → Add Credentials**:

- Kind: Secret text
- Secret: paste the same receiver token (do not paste it into a source file)
- ID: `fa23-bai-064-report-token`
- Description: Local report receiver token

The `receiver.py` process must remain running on the Windows host at port `5001`. The Agent sends reports to `http://host.docker.internal:5001/report`.

## 6. Create the Pipeline job

Create a new item with type **Pipeline** and this exact name:

`fa23-bai-064-assignment-pipeline`

Under Pipeline configuration select **Pipeline script from SCM**:

- SCM: Git
- Repository URL: `https://github.com/Saba-Hayat/DevOps-LabMid.git`
- Branch Specifier: `*/main`
- Script Path: `Jenkinsfile`

If the repository is private, configure a GitHub access credential in Jenkins and select it here. Save, then click **Build Now** once. The `pollSCM('H/2 * * * *')` trigger in the Jenkinsfile checks for GitHub changes about every two minutes after the initial job setup.

## 7. Pipeline stages and evidence

The Jenkinsfile contains the seven required stages:

1. Checkout
2. Environment Check
3. Install Dependencies
4. Test
5. Generate Report
6. Archive Artifacts
7. Send Report

A failed pytest run marks the Test stage and build as failed, but `catchError` allows report generation, archiving, and sending to continue. The JSON report contains the actual pytest results and counts.

Useful verification commands from PowerShell:

```powershell
docker ps
docker stats fa23-bai-064-jenkins-controller fa23-bai-064-jenkins-agent
```

In Jenkins, capture evidence of: Controller executors = 0; Agent online with one executor and the required label; build running on the Agent; Agent workspace; archived `pytest-report.json` and `reports/jenkins-test-report.json`; queueing while Agent is stopped; successful execution after Agent restarts.

## Important notes

- Do not commit `.env`, the Jenkins Agent secret, or the receiver token.
- Keep the local report receiver running before starting a pipeline build.
- The existing `.github/workflows/ci.yml` is from the Midterm GitHub Actions setup. Because this assignment requires Jenkins instead, disable that old workflow (for example, rename it to `ci.yml.disabled`) before pushing the Jenkins version, so GitHub Actions does not keep running the old CI in parallel.
- Keep the existing application, test cases, and `receiver.py` unchanged unless a verified issue requires a change.
