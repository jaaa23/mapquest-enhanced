def runCmd(String unixCommand, String windowsCommand) {
    if (isUnix()) {
        sh unixCommand
    } else {
        bat windowsCommand
    }
}

def basePython() {
    return env.PYTHON ?: (isUnix() ? 'python3' : 'py')
}

def venvPython() {
    return isUnix() ? '.venv/bin/python' : '.venv\\Scripts\\python.exe'
}

pipeline {
    agent any

    triggers {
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
                echo "Building commit ${env.GIT_COMMIT} from ${env.GIT_BRANCH}"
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
                    def lint = "-m flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics " +
                               "--exclude=original,.git,__pycache__,.venv"
                    runCmd("${venvPython()} ${lint}", "${venvPython()} ${lint}")
                }
            }
        }

        stage('Test') {
            steps {
                script {
                    runCmd("${venvPython()} -m unittest discover -s tests -v 2> test-results.txt",
                        "${venvPython()} -m unittest discover -s tests -v 2> test-results.txt")
                }
            }
        }

        stage('JS syntax') {
            steps {
                script {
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
            script {
                runCmd('cat test-results.txt || true', 'type test-results.txt 2> nul & exit /b 0')
            }
            archiveArtifacts artifacts: 'test-results.txt', allowEmptyArchive: true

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
