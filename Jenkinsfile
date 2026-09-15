// =============================================================================
// AWS DevOps Platform — Jenkinsfile
// Seminar Topic: IaC Security in DevSecOps Using Checkov
//
// Baseline integration mode:
//   Checkov findings are reported and archived but are NOT currently
//   enforced as a pipeline gate. Genuine execution errors still fail the build.
// =============================================================================

pipeline {

    agent any

    options {
        buildDiscarder(logRotator(numToKeepStr: '10'))
        timeout(time: 15, unit: 'MINUTES')
        timestamps()
    }

    environment {
        SCAN_TARGET = 'terraform'
        REPORT_DIR  = 'checkov-reports'
    }

    stages {

        // ---------------------------------------------------------------------
        // Stage 1: Checkout
        // ---------------------------------------------------------------------
        stage('Checkout') {
            steps {
                echo '=== Stage 1: Checkout ==='
                checkout scm
                bat 'echo Workspace: %WORKSPACE%'
                bat 'dir /b'
            }
        }

        // ---------------------------------------------------------------------
        // Stage 2: Verify Checkov
        // Fails the build here with a clear message if Checkov is not on PATH.
        // ---------------------------------------------------------------------
        stage('Verify Checkov') {
            steps {
                echo '=== Stage 2: Verify Checkov ==='
                bat 'checkov --version'
            }
        }

        // ---------------------------------------------------------------------
        // Stage 3: IaC Security Scan
        //
        // Exit code handling:
        //   0 — all checks passed
        //   1 — scan ran successfully; one or more policy findings detected
        //   2+ — Checkov failed to execute (configuration error, missing files, etc.)
        //
        // Exit code 1 is an expected outcome in baseline mode and does NOT
        // fail this stage. Exit code 2 or higher is a genuine execution error
        // and WILL fail the build so it is not silently ignored.
        // ---------------------------------------------------------------------
        stage('IaC Security Scan') {
            steps {
                echo '=== Stage 3: IaC Security Scan ==='
                echo 'Scan target : terraform/'
                echo 'Framework   : terraform'
                echo 'Flags       : --skip-download'
                echo '------------------------------------------------------------'

                script {
                    def exitCode = bat(
                        returnStatus: true,
                        script: 'checkov -d %SCAN_TARGET% --framework terraform --skip-download'
                    )
                    echo "------------------------------------------------------------"
                    echo "Checkov exit code: ${exitCode}"

                    if (exitCode == 0) {
                        echo 'Result: All checks passed.'
                    } else if (exitCode == 1) {
                        echo 'Result: Checkov findings detected. Baseline mode — continuing pipeline.'
                        echo 'Review the findings above. Reports will be generated and archived.'
                    } else {
                        error("Checkov execution failed with exit code ${exitCode}. Check the scan target and Checkov installation.")
                    }
                }
            }
        }

        // ---------------------------------------------------------------------
        // Stage 4: Generate Reports
        //
        // Runs Checkov twice — once per output format — because Checkov 3.x
        // does not reliably combine multiple -o flags in a single invocation.
        //
        // The same exit-code logic applies: exit 1 (findings) is expected
        // and does not fail this stage; exit 2+ is a genuine error.
        // ---------------------------------------------------------------------
        stage('Generate Reports') {
            steps {
                echo '=== Stage 4: Generate Reports ==='
                bat 'if not exist %REPORT_DIR% mkdir %REPORT_DIR%'

                script {
                    // --- CSV ---
                    echo 'Generating CSV report...'
                    def csvExit = bat(
                        returnStatus: true,
                        script: 'checkov -d %SCAN_TARGET% --framework terraform --skip-download -o csv --output-file-path %REPORT_DIR%'
                    )
                    if (csvExit > 1) {
                        error("CSV report generation failed with exit code ${csvExit}.")
                    }
                    echo "CSV complete (exit ${csvExit})."

                    // --- SARIF ---
                    echo 'Generating SARIF report...'
                    def sarifExit = bat(
                        returnStatus: true,
                        script: 'checkov -d %SCAN_TARGET% --framework terraform --skip-download -o sarif --output-file-path %REPORT_DIR%'
                    )
                    if (sarifExit > 1) {
                        error("SARIF report generation failed with exit code ${sarifExit}.")
                    }
                    echo "SARIF complete (exit ${sarifExit})."
                }

                echo 'Report directory contents:'
                bat 'dir %REPORT_DIR%'
            }
        }

        // ---------------------------------------------------------------------
        // Stage 5: Archive Reports
        // Attaches checkov-reports/ to the Jenkins build as downloadable artifacts.
        // No Checkov-specific plugin required.
        // ---------------------------------------------------------------------
        stage('Archive Reports') {
            steps {
                echo '=== Stage 5: Archive Reports ==='
                archiveArtifacts(
                    artifacts: 'checkov-reports/**',
                    allowEmptyArchive: false,
                    fingerprint: true
                )
                echo 'Reports archived. Download from the Build Artifacts section.'
            }
        }

        // ---------------------------------------------------------------------
        // Stage 6: Security Gate — DISABLED (Version 2 placeholder)
        //
        // To activate in a future version:
        //   1. Uncomment this stage.
        //   2. Remove the `exitCode == 1` exception from Stage 3 and Stage 4,
        //      or add targeted --check / --skip-check flags here.
        //   3. Jenkins will fail the build when Checkov exits 1.
        // ---------------------------------------------------------------------

        /*
        stage('Security Gate') {
            steps {
                echo '=== Stage 6: Security Gate ==='
                bat 'checkov -d %SCAN_TARGET% --framework terraform --skip-download'
            }
        }
        */

    }

    post {
        always {
            echo '============================================================'
            echo "Build result: ${currentBuild.currentResult}"
            echo 'Checkov reports available under Build Artifacts.'
            echo '============================================================'
        }
        success {
            echo 'Pipeline completed successfully. Review console output for Checkov summary.'
        }
        failure {
            echo 'Pipeline FAILED.'
            echo 'Stage 2 failure = Checkov not on agent PATH. Run: pip install checkov'
            echo 'Stage 3/4 failure = Checkov execution error (exit code 2+). Check scan target.'
        }
    }
}