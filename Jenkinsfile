pipeline {
  agent any

  options {
    timestamps()
    buildDiscarder(logRotator(numToKeepStr: '10'))
  }

  triggers {
    pollSCM('H/2 * * * *')   // verifie GitHub toutes les 2 minutes
  }

  environment {
    IMAGE = 'devops-pi-app'
    TAG   = "${env.BUILD_NUMBER}"
  }

  stages {
    stage('Tests') {
      steps {
        sh 'docker build --target test -t $IMAGE:test .'
      }
    }

    stage('Build image') {
      steps {
        sh 'docker build --target prod --build-arg APP_VERSION=$TAG -t $IMAGE:$TAG -t $IMAGE:latest .'
      }
    }

    stage('Deploy staging') {
      steps {
        sh '''
          docker rm -f app-staging || true
          docker run -d --name app-staging -p 5001:5000 $IMAGE:$TAG
        '''
      }
    }

    stage('Smoke test') {
      steps {
        sh '''
          for i in $(seq 1 15); do
            if curl -fs http://host.docker.internal:5001/health; then exit 0; fi
            sleep 2
          done
          echo "Le staging ne repond pas"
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
          docker rm -f app-prod || true
          docker run -d --name app-prod --restart unless-stopped -p 5000:5000 $IMAGE:$TAG
        '''
      }
    }

    stage('Deploy monitoring') {
      steps {
        sh '''
          docker compose -p monitoring -f monitoring/docker-compose.yml up -d
          docker kill -s HUP prometheus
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
      echo 'Echec : la production n a pas ete modifiee'
    }
  }
}
