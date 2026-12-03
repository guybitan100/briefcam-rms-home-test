pipeline {
  agent { label 'docker' }
  options { timestamps(); timeout(time: 25, unit: 'MINUTES'); disableConcurrentBuilds() }
  parameters {
    booleanParam(name: 'OFFLINE', defaultValue: false, description: 'Unit tests only; not release validation')
    string(name: 'MAX_FAILURES', defaultValue: '0', description: 'Allowed assertion failures')
    string(name: 'RANDOM_SEED', defaultValue: '42', description: 'Reproduce selection')
    booleanParam(name: 'PUSH_IMAGE', defaultValue: false, description: 'Push the tested image to REGISTRY (uses the registry-credentials Jenkins credential)')
    string(name: 'REGISTRY', defaultValue: 'ghcr.io/guybitan100', description: 'Registry and namespace for PUSH_IMAGE')
  }
  stages {
    stage('Checkout and validate') {
      steps {
        script {
          if (params.PUSH_IMAGE && !(params.REGISTRY ==~ /[a-z0-9.-]+(:[0-9]+)?(\/[a-z0-9._-]+)+/)) { error("REGISTRY must look like host/namespace, got '${params.REGISTRY}'") }
          if (!(params.MAX_FAILURES ==~ /\d+/)) { error("MAX_FAILURES must be a non-negative integer, got '${params.MAX_FAILURES}'") }
          if (params.RANDOM_SEED && !(params.RANDOM_SEED ==~ /-?\d+/)) { error("RANDOM_SEED must be an integer, got '${params.RANDOM_SEED}'") }
          env.RUN_NAME = "rms-${env.BUILD_TAG.replaceAll('[^a-zA-Z0-9_.-]', '-')}"
          env.SOURCE_REVISION = sh(script: 'git rev-parse HEAD', returnStdout: true).trim()
          env.PIPELINE_RUN_ID = env.BUILD_TAG
          // BUILD_TAG is unique per job and build, so parallel jobs never share (or delete) an image.
          env.IMAGE = "milestone-rms:${sh(script:'git rev-parse --short HEAD',returnStdout:true).trim()}-${env.RUN_NAME}"
        }
        sh 'rm -rf artifacts && mkdir artifacts && chmod 777 artifacts; python3 -m compileall -q rms tests; sh -n run.sh; git rev-parse HEAD > artifacts/revision.txt; docker version'
      }
    }
    stage('Build and tag') { steps { sh 'docker build --label org.opencontainers.image.revision="$(git rev-parse HEAD)" -t "$IMAGE" .' } }
    stage('Vulnerability scan') {
      // Fails on fixable CRITICAL vulnerabilities, like the GitHub Actions image job.
      steps { sh 'docker run --rm -v /var/run/docker.sock:/var/run/docker.sock aquasec/trivy:0.77.0 image --quiet --severity CRITICAL --ignore-unfixed --exit-code 1 "$IMAGE"' }
    }
    stage('Execute and quality gate') {
      steps {
        sh '''docker run --rm --name "$RUN_NAME" --shm-size=1g -e OFFLINE -e MAX_FAILURES -e RANDOM_SEED -e SOURCE_REVISION -e PIPELINE_RUN_ID -v "$WORKSPACE/artifacts:/artifacts" "$IMAGE"'''
        script { if (params.OFFLINE) { unstable('Offline checks only; live validation not executed') } }
      }
    }
    stage('Publish image') {
      when { expression { params.PUSH_IMAGE && !params.OFFLINE && currentBuild.currentResult == 'SUCCESS' } }
      steps {
        // Credentials come from the Jenkins credential store, are masked in the log,
        // reach docker through stdin only, and the login is removed afterwards.
        withCredentials([usernamePassword(credentialsId: 'registry-credentials', usernameVariable: 'REG_USER', passwordVariable: 'REG_PASS')]) {
          sh '''set -eu
          target="$REGISTRY/milestone-rms:$SOURCE_REVISION"
          registry_host="${REGISTRY%%/*}"
          printf '%s' "$REG_PASS" | docker login "$registry_host" -u "$REG_USER" --password-stdin
          trap 'docker logout "$registry_host" >/dev/null 2>&1 || true; docker image rm "$target" >/dev/null 2>&1 || true' EXIT
          docker tag "$IMAGE" "$target"
          docker push "$target"'''
        }
      }
    }
  }
  post {
    always {
      script {
        try {
          if (fileExists('artifacts/workflow-summary.json')) {
            def status = new groovy.json.JsonSlurperClassic().parseText(readFile('artifacts/workflow-summary.json'))
            currentBuild.description = "${status.workflow_status}: ${status.counts.passed} passed, ${status.counts.failure} failed, ${status.counts.error} errors"
            if (status.workflow_status == 'CONDITIONAL') { unstable('Conditional execution; not release-ready') }
          } else {
            currentBuild.description = 'No execution summary available'
          }
          archiveArtifacts artifacts: 'artifacts/**', allowEmptyArchive: true
          junit allowEmptyResults: true, testResults: 'artifacts/junit.xml', skipMarkingBuildUnstable: true
        } finally {
          sh '''if [ -n "${RUN_NAME:-}" ]; then docker rm -f "$RUN_NAME" 2>/dev/null || true; fi
          if [ -n "${IMAGE:-}" ]; then docker image rm "$IMAGE" 2>/dev/null || true; fi'''
        }
      }
    }
  }
}
