FROM eclipse-temurin:17-jre-jammy AS base
RUN apt-get update && apt-get install -y --no-install-recommends curl unzip ca-certificates && rm -rf /var/lib/apt/lists/*

FROM base AS perfmon
WORKDIR /agent
RUN curl -fsSL --retry 3 https://github.com/undera/perfmon-agent/releases/download/2.2.3/ServerAgent-2.2.3.zip -o agent.zip && unzip -q agent.zip
ENTRYPOINT ["bash","startAgent.sh","--no-exec","--udp-port","0","--tcp-port","4444"]

FROM base AS jmeter
WORKDIR /opt
RUN set -eu; file=apache-jmeter-5.6.3.tgz; url=https://archive.apache.org/dist/jmeter/binaries/$file; \
    curl -fsSL --retry 3 "$url" -o "$file"; curl -fsSL --retry 3 "$url.sha512" -o checksum; \
    grep -iq "$(sha512sum "$file" | cut -d' ' -f1)" checksum; \
    tar xzf "$file"; mv apache-jmeter-5.6.3 jmeter; rm "$file" checksum
WORKDIR /opt/jmeter
RUN set -eu; repo=https://repo.maven.apache.org/maven2; \
    curl -fsSL --retry 3 "$repo/org/postgresql/postgresql/42.7.7/postgresql-42.7.7.jar" -o lib/postgresql.jar; \
    curl -fsSL --retry 3 "$repo/kg/apc/cmdrunner/2.3/cmdrunner-2.3.jar" -o lib/cmdrunner-2.3.jar; \
    curl -fsSL --retry 3 "$repo/kg/apc/jmeter-plugins-manager/1.10/jmeter-plugins-manager-1.10.jar" -o lib/ext/jmeter-plugins-manager-1.10.jar; \
    java -cp lib/ext/jmeter-plugins-manager-1.10.jar org.jmeterplugins.repository.PluginManagerCMDInstaller; \
    sh bin/PluginsManagerCMD.sh install jpgc-casutg,jpgc-perfmon,jpgc-csl,jpgc-autostop,jpgc-graphs-basic; \
    sh bin/PluginsManagerCMD.sh status; bin/jmeter -v
ENTRYPOINT ["/opt/jmeter/bin/jmeter"]
