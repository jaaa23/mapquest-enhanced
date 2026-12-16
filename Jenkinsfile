// Jenkins pipeline (TKT-502) with Webex build notices (TKT-503).
//
// Runs the same checks as .github/workflows/ci.yml (flake8, unit tests,
// JavaScript syntax) on every new commit to main. Jenkins polls GitHub every
// minute, because GitHub cannot send webhooks to a Jenkins on a laptop.
// At the end of every build, ci_notify.py posts the result to the team's
// Webex room. Setup steps are in README.md, "Jenkins pipeline".
//
// Works on a Windows or a Linux/Mac Jenkins: every command has an sh and a bat form.

// Run one command with sh on Linux/Mac or bat on Windows.
def runCmd(String unixCommand, String windowsCommand) {
    if (isUnix()) {
        sh unixCommand
    } else {
        bat windowsCommand
    }
}

// The Python that creates the virtual environment. Set a global PYTHON variable
// in Jenkins (Manage Jenkins > System > Environment variables) to the full path of
// python.exe if the Jenkins service cannot find Python on its own.
// PYTHON must be the full path to python.exe only, with no extra arguments,
// because the Install stage puts quotes around it (the path may contain spaces).
def basePython() {
    return env.PYTHON ?: (isUnix() ? 'python3' : 'py')
}

// The Python inside the virtual environment created by the Install stage.
def venvPython() {
    return isUnix() ? '.venv/bin/python' : '.venv\\Scripts\\python.exe'
}

pipeline {
    agent any

    triggers {
        // Check GitHub for new commits every minute.
        pollSCM('* * * * *')
    }

    options {
        timeout(time: 10, unit: 'MINUTES')
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    stages {
        stage('Checkout') {
            steps {
                // Jenkins has already checked out the commit; show which one,
                // so it can be matched with the commit hash on GitHub.
                echo "Building commit ${env.GIT_COMMIT} from ${env.GIT_BRANCH}"
                // Delete the previous build's report, so it is never shown as this build's.
                script {
                    runCmd('rm -f test-results.txt', 'if exist test-results.txt del /q test-results.txt')
                }
            }
        }

        stage('Install') {
            steps {
                script {
                    runCmd("\"${basePython()}\" -m venv .venv",
                        "\"${basePython()}\" -m venv .venv")
                    runCmd("${venvPython()} -m pip install --upgrade pip",
                        "${venvPython()} -m pip install --upgrade pip")
                    runCmd("${venvPython()} -m pip install -r requirements.txt flake8",
                        "${venvPython()} -m pip install -r requirements.txt flake8")
                }
            }
        }

        stage('Lint') {
            steps {
                script {
                    // Same rules as GitHub Actions: syntax errors and undefined names only.
                    def lint = "-m flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics " +
                               "--exclude=original,.git,__pycache__,.venv"
                    runCmd("${venvPython()} ${lint}", "${venvPython()} ${lint}")
                }
            }
        }

        stage('Test') {
            steps {
                script {
                    // unittest writes its report to stderr; keep a copy for the archive.
                    runCmd("${venvPython()} -m unittest discover -s tests -v 2> test-results.txt",
                        "${venvPython()} -m unittest discover -s tests -v 2> test-results.txt")
                }
            }
        }

        stage('JS syntax') {
            steps {
                script {
                    // Like ci.yml: check every file, then fail at the end if any had an error.
                    runCmd('''
                        status=0
                        for file in static/js/*.js; do
                          echo "node --check $file"
                          node --check "$file" || status=1
                        done
                        exit $status
                    ''', '''
                        @echo off
                        set status=0
                        for %%f in (static\\js\\*.js) do (
                          echo node --check %%f
                          node --check "%%f" || set status=1
                        )
                        exit /b %status%
                    ''')
                }
            }
        }
    }

    post {
        always {
            // Show the test report in the console and keep it with the build.
            script {
                runCmd('cat test-results.txt || true', 'type test-results.txt 2> nul & exit /b 0')
            }
            archiveArtifacts artifacts: 'test-results.txt', allowEmptyArchive: true

            // TKT-503: post the result to Webex. The token and room ID come from the
            // Jenkins credentials "webex-token" and "webex-room-id" and are never printed.
            // If they are missing or Webex is down, the build result does not change.
            script {
                try {
                    withCredentials([string(credentialsId: 'webex-token', variable: 'WEBEX_TOKEN'),
                                     string(credentialsId: 'webex-room-id', variable: 'WEBEX_ROOM_ID')]) {
                        if (fileExists(isUnix() ? '.venv/bin/python' : '.venv/Scripts/python.exe')) {
                            def result = currentBuild.currentResult
                            if (isUnix()) {
                                sh(script: "${venvPython()} ci_notify.py ${result}", returnStatus: true)
                            } else {
                                bat(script: "${venvPython()} ci_notify.py ${result}", returnStatus: true)
                            }
                        } else {
                            echo 'Webex build notice skipped: the Install stage did not create .venv.'
                        }
                    }
                } catch (error) {
                    // Most often: the two credentials were not added to Jenkins yet.
                    echo 'Webex build notice skipped (credentials missing or Webex unreachable).'
                }
            }
        }
        success {
            echo 'All checks passed: flake8, unit tests and JavaScript syntax.'
        }
        failure {
            echo 'A check failed. Open the failed stage above to see why.'
        }
    }
}
