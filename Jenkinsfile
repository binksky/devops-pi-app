pipeline {
  agent any

  options {
    timestamps()
    disableConcurrentBuilds()            // un seul build a la fois
    buildDiscarder(logRotator(numToKeepStr: '10'))
  }

  triggers {
    pollSCM('H/2 * * * *')               // verifie GitHub toutes les 2 minutes
  }

  environment {
    REGISTRY = 'localhost:5050'
    IMAGE    = 'localhost:5050/devops-pi-app'
  }

  stages {
    stage('Preparation') {
      steps {
        script {
          env.SHORT_SHA = sh(script: 'git rev-parse --short=7 HEAD', returnStdout: true).trim()
          env.TAG = "${env.BUILD_NUMBER}-${env.SHORT_SHA}"
        }
        echo "Version construite : ${env.TAG}"
        sh 'rm -rf reports && mkdir -p reports'
      }
    }

    stage('Image de test') {
      steps {
        sh 'docker build --target test -t devops-pi-app:test .'
      }
    }

    stage('Lint') {
      steps {
        sh 'docker run --rm devops-pi-app:test ruff check --no-cache .'
      }
    }

    stage('Tests et couverture') {
      steps {
        sh '''
          docker run --rm --user "$(id -u):$(id -g)" \
            -e COVERAGE_FILE=/reports/.coverage \
            -v "$WORKSPACE/reports:/reports" \
            devops-pi-app:test \
            pytest -q -p no:cacheprovider \
              --junitxml=/reports/junit.xml \
              --cov=app --cov-report=term --cov-report=xml:/reports/coverage.xml \
              --cov-fail-under=80
        '''
      }
      post {
        always {
          junit allowEmptyResults: true, testResults: 'reports/junit.xml'
          archiveArtifacts allowEmptyArchive: true, artifacts: 'reports/coverage.xml'
        }
      }
    }

    stage('Analyse SonarQube') {
      environment {
        SONAR_SCANNER_OPTS = '-Xmx512m'   // limite la memoire de l'analyseur
      }
      steps {
        // Le rapport indique /app (chemin dans le conteneur de test) : on le remplace par le workspace
        sh 'sed -i "s#<source>/app</source>#<source>$WORKSPACE</source>#" reports/coverage.xml'
        withSonarQubeEnv('sonarqube') {
          sh "${tool 'sonar-scanner'}/bin/sonar-scanner -Dsonar.projectVersion=${env.TAG}"
        }
      }
    }

    stage('Quality Gate') {
      steps {
        timeout(time: 5, unit: 'MINUTES') {
          waitForQualityGate abortPipeline: true
        }
      }
    }

    stage('Build image') {
      steps {
        sh 'docker build --target prod --build-arg APP_VERSION=$TAG --build-arg GIT_COMMIT=$SHORT_SHA -t $IMAGE:$TAG .'
      }
    }

    stage('Publication registre') {
      steps {
        sh '''
          docker push $IMAGE:$TAG
          docker image rm $IMAGE:$TAG
        '''
      }
    }

    stage('Deploy staging') {
      steps {
        sh '''
          docker pull $IMAGE:$TAG
          docker rm -f app-staging || true
          docker run -d --name app-staging -p 5001:5000 $IMAGE:$TAG
        '''
      }
    }

    stage('Smoke test') {
      steps {
        sh '''
          for i in $(seq 1 15); do
            if curl -fs http://host.docker.internal:5001/health > /dev/null \
               && curl -fs http://host.docker.internal:5001/api/version | grep -q "$TAG"; then
              echo "OK : le staging repond et annonce $TAG"
              exit 0
            fi
            sleep 2
          done
          echo "Le staging ne repond pas avec la version $TAG"
          exit 1
        '''
      }
    }

    stage('Validation') {
      steps {
        timeout(time: 15, unit: 'MINUTES') {
          input message: 'Deployer cette version en production ?', ok: 'Deployer'
        }
      }
    }

    stage('Deploy production') {
      steps {
        sh '''
          PREV=$(docker inspect --format '{{.Config.Image}}' app-prod 2>/dev/null || true)
          echo "Version en place : ${PREV:-aucune}"
          echo "$PREV" > previous_image.txt
          docker rm -f app-prod || true
          docker run -d --name app-prod --restart unless-stopped -p 5000:5000 $IMAGE:$TAG
        '''
      }
    }

    stage('Verification production') {
      steps {
        sh '''
          for i in $(seq 1 15); do
            if curl -fs http://host.docker.internal:5000/health > /dev/null \
               && curl -fs http://host.docker.internal:5000/api/version | grep -q "$TAG"; then
              echo "OK : la production repond et annonce $TAG (essai $i)"
              exit 0
            fi
            sleep 2
          done
          PREV=$(cat previous_image.txt)
          echo "ECHEC : la production ne repond pas avec la version $TAG"
          if [ -n "$PREV" ]; then
            echo "Retour automatique a $PREV"
            docker rm -f app-prod || true
            docker run -d --name app-prod --restart unless-stopped -p 5000:5000 "$PREV"
          fi
          exit 1
        '''
      }
    }

    stage('Deploy monitoring') {
      steps {
        sh '''
          docker compose -p monitoring -f monitoring/docker-compose.yml up -d
          docker restart prometheus
        '''
      }
    }
  }

  post {
    always {
      sh 'docker rm -f app-staging || true'
      sh 'docker image prune -f'
    }
    success {
      echo "Version ${env.TAG} en production sur le port 5000"
    }
    failure {
      echo 'Echec : voir l etape en rouge'
    }
  }
}
