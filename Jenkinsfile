// AP Invoice regression pipeline
//  - every commit: unit tests + AI accuracy gate + API smoke + BDD @smoke
//  - nightly (or SUITE=regression): full API + BDD regression including UI
pipeline {
    agent any

    parameters {
        choice(name: 'SUITE', choices: ['smoke', 'regression'], description: 'Which test suite to run')
    }

    triggers {
        cron('H 2 * * 1-5')   // nightly regression on weekdays around 2 AM
    }

    environment {
        APP_ENV   = 'test'
        DB_PATH   = "${WORKSPACE}/ap_ci.db"
        BASE_URL  = 'http://localhost:8000'
        LLM_PROVIDER = 'mock'
    }

    options {
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    stages {
        stage('Set up Python') {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install -q -r requirements.txt
                    python -m data.generate_invoices
                '''
            }
        }

        stage('Unit + API tests (pytest)') {
            steps {
                sh '. .venv/bin/activate && mkdir -p reports && pytest -m "not eval" --junitxml=reports/pytest.xml'
            }
        }

        stage('AI extraction accuracy gate') {
            steps {
                sh '. .venv/bin/activate && python -m eval.evaluate_extraction'
            }
        }

        stage('Start app') {
            steps {
                sh '''
                    . .venv/bin/activate
                    nohup uvicorn app.main:app --port 8000 > reports/app.log 2>&1 &
                    for i in $(seq 1 20); do curl -sf $BASE_URL/api/health && exit 0; sleep 1; done
                    echo "App did not start"; exit 1
                '''
            }
        }

        stage('API regression (Postman/Newman)') {
            steps {
                sh '''
                    npx --yes -p newman -p newman-reporter-htmlextra newman run postman/AP_Invoice_API.postman_collection.json \
                        -e postman/local.postman_environment.json \
                        -r cli,junit,htmlextra \
                        --reporter-junit-export reports/newman.xml \
                        --reporter-htmlextra-export reports/newman.html
                '''
            }
        }

        stage('BDD tests (Cucumber + Selenium + RestAssured)') {
            steps {
                script {
                    def tags = params.SUITE == 'smoke' ? '@smoke' : '@regression'
                    dir('java-tests') {
                        sh "mvn -B -q test -Dcucumber.filter.tags='${tags}' -DbaseUrl=${env.BASE_URL} -Dheadless=true"
                    }
                }
            }
        }
    }

    post {
        always {
            sh 'pkill -f "uvicorn app.main:app" || true'
            junit allowEmptyResults: true, testResults: 'reports/*.xml, java-tests/target/cucumber-reports/*.xml'
            archiveArtifacts allowEmptyArchive: true,
                artifacts: 'reports/**, java-tests/target/cucumber-reports/**'
        }
        failure {
            echo 'Regression failed: check the Newman and Cucumber HTML reports in the build artifacts.'
        }
    }
}
