pipeline {
    agent {
        docker { image 'python:3.11-slim' }
    }

    environment {
        AWS_DEFAULT_REGION = 'us-east-1'
        AWS_ACCESS_KEY_ID = 'testing'
        AWS_SECRET_ACCESS_KEY = 'testing'
    }

    options {
        timeout(time: 15, unit: 'MINUTES')
        ansiColor('xterm')
        timestamps()
    }

    stages {
        stage('Setup') {
            steps {
                sh 'pip install --upgrade pip'
                sh 'pip install -r requirements-dev.txt'
            }
        }

        stage('Lint') {
            parallel {
                stage('ruff') { steps { sh 'ruff check .' } }
                stage('black') { steps { sh 'black --check .' } }
            }
        }

        stage('Unit Tests') {
            steps {
                sh 'pytest tests/unit -v --cov=src --junitxml=reports/junit.xml'
            }
            post {
                always { junit 'reports/junit.xml' }
            }
        }

        stage('Validate IaC') {
            steps {
                sh '''
                    python -c "import json, glob; [json.load(open(f)) for f in glob.glob('src/stepfunctions/*.asl.json')]"
                '''
            }
        }
    }

    post {
        success { echo 'Pipeline green' }
        failure { echo 'Pipeline failed — inspect stage logs' }
    }
}
