FROM docker:29-cli AS docker

FROM jenkins/jenkins:2.580.3-lts-jdk21
USER root
COPY --from=docker /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker /usr/local/libexec/docker/cli-plugins/docker-buildx /usr/local/libexec/docker/cli-plugins/docker-buildx
ARG VERSI_KUBECTL=v1.37.0
RUN sumber="https://dl.k8s.io/release/${VERSI_KUBECTL}/bin/linux/$(dpkg --print-architecture)/kubectl" \
    && curl -fsSLo /usr/local/bin/kubectl "$sumber" \
    && curl -fsSLo /tmp/sidik "$sumber.sha256" \
    && echo "$(cat /tmp/sidik)  /usr/local/bin/kubectl" > /tmp/cek \
    && sha256sum --check --quiet /tmp/cek \
    && chmod 755 /usr/local/bin/kubectl \
    && git config --system --add safe.directory '*'
USER jenkins
COPY jenkins/plugins.txt /usr/share/jenkins/ref/plugins.txt
RUN jenkins-plugin-cli --plugin-file /usr/share/jenkins/ref/plugins.txt
COPY jenkins/casc.yaml /usr/share/jenkins/casc.yaml
COPY jenkins/langsung.groovy /usr/share/jenkins/ref/init.groovy.d/langsung.groovy
ENV CASC_JENKINS_CONFIG=/usr/share/jenkins/casc.yaml \
    JENKINS_OPTS=--prefix=/jenkins \
    KUBECONFIG=/kube/config \
    JAVA_OPTS="-Xmx512m -Duser.timezone=Asia/Jakarta -Djenkins.install.runSetupWizard=false -Dhudson.plugins.git.GitSCM.ALLOW_LOCAL_CHECKOUT=true"
