pipeline {
  agent { label 'docker' }
  options { timestamps(); timeout(time: 25, unit: 'MINUTES'); disableConcurrentBuilds() }
  parameters {
    booleanParam(name: 'OFFLINE', defaultValue: false, description: 'Unit tests only; not release validation')
    string(name: 'MAX_FAILURES', defaultValue: '0', description: 'Allowed assertion failures')
    string(name: 'RANDOM_SEED', defaultValue: '42', description: 'Reproduce selection')
  }
  stages {
    stage('Checkout and validate') {
      steps {
        script {
          env.RUN_NAME = "rms-${env.BUILD_TAG.replaceAll('[^a-zA-Z0-9_.-]', '-')}"
          env.IMAGE = "briefcam-rms:${sh(script:'git rev-parse --short HEAD',returnStdout:true).trim()}-${env.BUILD_NUMBER}"
        }
        sh 'rm -rf artifacts && mkdir artifacts && chmod 777 artifacts; python3 -m compileall -q rms tests; git rev-parse HEAD > artifacts/revision.txt; docker version'
      }
    }
    stage('Build and tag') { steps { sh 'docker build --label org.opencontainers.image.revision="$(git rev-parse HEAD)" -t "$IMAGE" .' } }
    stage('Execute and quality gate') {
      steps {
        sh '''docker run --rm --name "$RUN_NAME" --shm-size=1g -e OFFLINE -e MAX_FAILURES -e RANDOM_SEED -v "$WORKSPACE/artifacts:/artifacts" "$IMAGE"'''
        script { if (params.OFFLINE) { unstable('Offline checks only; live validation not executed') } }
      }
    }
  }
  post {
    always {
      script {
        try {
          junit allowEmptyResults: true, testResults: 'artifacts/junit.xml', skipMarkingBuildUnstable: true
          archiveArtifacts artifacts: 'artifacts/**', allowEmptyArchive: true
        } finally {
          sh '''if [ -n "${RUN_NAME:-}" ]; then docker rm -f "$RUN_NAME" 2>/dev/null || true; fi
          if [ -n "${IMAGE:-}" ]; then docker image rm "$IMAGE" 2>/dev/null || true; fi'''
        }
      }
    }
  }
}
