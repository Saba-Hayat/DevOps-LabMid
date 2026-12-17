pipeline {
    agent {
        label 'fa23-bai-064-linux'
    }

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout(true)
        buildDiscarder(logRotator(numToKeepStr: '20', artifactNumToKeepStr: '20'))
        timeout(time: 20, unit: 'MINUTES')
    }

    // Poll GitHub for changes. The Pipeline job must be configured as
    // "Pipeline script from SCM" and point to the main branch.
    triggers {
        pollSCM('H/2 * * * *')
    }

    stages {
        stage('Checkout') {
            steps {
                deleteDir()
                checkout scm
            }
        }

        stage('Environment Check') {
            steps {
                echo "Job Name: ${env.JOB_NAME}"
                echo "Build Number: ${env.BUILD_NUMBER}"
                echo "Agent Name: ${env.NODE_NAME}"
                sh '''
                    set -eu
                    echo "Workspace: $WORKSPACE"
                    python3 --version
                    git --version
                    git rev-parse --short HEAD
                '''
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    set -eu
                    python3 -m venv .venv-ci
                    .venv-ci/bin/python -m pip install --upgrade pip
                    .venv-ci/bin/python -m pip install -r requirements.txt
                '''
            }
        }

        stage('Test') {
            steps {
                // A failing pytest command marks this stage/build as FAILED,
                // but catchError lets reporting, archiving and delivery continue.
                catchError(
                    buildResult: 'FAILURE',
                    stageResult: 'FAILURE',
                    message: 'Tests failed. The pipeline will continue to generate, archive and send the JSON report.'
                ) {
                    sh '''
                        set -eu
                        .venv-ci/bin/python -m pytest -v --json-report --json-report-file=pytest-report.json
                    '''
                }
            }
        }

        stage('Generate Report') {
            steps {
                // Uses Python standard-library modules only, so it can create a
                // diagnostic JSON even when pytest cannot produce its own file.
                sh 'python3 scripts/generate_test_report.py'
            }
        }

        stage('Archive Artifacts') {
            steps {
                archiveArtifacts(
                    artifacts: 'pytest-report.json,reports/jenkins-test-report.json',
                    allowEmptyArchive: true,
                    fingerprint: true
                )
            }
        }

        stage('Send Report') {
            steps {
                withCredentials([
                    string(
                        credentialsId: 'fa23-bai-064-report-token',
                        variable: 'REPORT_TOKEN'
                    )
                ]) {
                    // The sender uses Python's standard library, not requests.
                    sh 'python3 scripts/send_report.py'
                }
            }
        }
    }

    post {
        always {
            echo "Pipeline completed with result: ${currentBuild.currentResult}"
            echo "Build URL: ${env.BUILD_URL}"
        }
    }
}
