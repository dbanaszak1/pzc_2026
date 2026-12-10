Zadanie 2.3

Commit bazowy: f2e5c7ea7439b50199b7ecd067576aa3976ee7ee
Procfile: web: java -jar target/java-getting-started-1.0.0-SNAPSHOT.jar
Docker: Client 28.2.2, Server 28.2.2
pack: 0.40.9
heroku/builder:24 - sha256:285896eacd86e61bdf7a4cc4cf7183f001adac54701f424442b991506b13e95c
paketobuildpacks/builder-jammy-base:latest - sha256:fe6385738b2d86f29328eca56c0ca433f96d2b34fcef7adb97ae2502c4c876f0

Przewidywania
Heroku: java -jar target/java-getting-started-1.0.0-SNAPSHOT.jar z Procfile, GET / 200
Paketo: java -jar target/java-getting-started-1.0.0-SNAPSHOT.jar z Procfile, GET / 200

Odtworzenie

git clone https://github.com/heroku/java-getting-started.git
cd java-getting-started
git switch -c porownanie-builderow f2e5c7ea7439b50199b7ecd067576aa3976ee7ee
pack build pzc-java-heroku --path . --builder heroku/builder:24 --docker-host inherit
pack build pzc-java-paketo --path . --builder paketobuildpacks/builder-jammy-base:latest --docker-host inherit
docker run -d --name java-heroku -e PORT=8080 -p 127.0.0.1:8081:8080 pzc-java-heroku
docker run -d --name java-paketo -e PORT=8080 -p 127.0.0.1:8082:8080 pzc-java-paketo
curl -i http://127.0.0.1:8081/
curl -i http://127.0.0.1:8082/

Wyniki
Heroku: Java 17, start java -jar target/java-getting-started-1.0.0-SNAPSHOT.jar, plik /workspace/target/java-getting-started-1.0.0-SNAPSHOT.jar, GET / 200
Paketo: Java 21, start java -jar target/java-getting-started-1.0.0-SNAPSHOT.jar, plik /workspace/BOOT-INF/classes/com/heroku/java/GettingStartedApplication.class, brak odpowiedzi

Log Paketo:
Using buildpack default Java version 21
Removing source code
Restoring application artifact
Error: Unable to access jarfile target/java-getting-started-1.0.0-SNAPSHOT.jar

Paketo rozpakowuje JAR do /workspace, więc pliku z Procfile nie ma. Awaria przy uruchomieniu.

Poprawka (Paketo)

docker rm -f java-paketo
pack build pzc-java-paketo --path . --builder paketobuildpacks/builder-jammy-base:latest --docker-host inherit --default-process executable-jar
docker run -d --name java-paketo -e PORT=8080 -p 127.0.0.1:8082:8080 pzc-java-paketo

Proces: executable-jar (default) java org.springframework.boot.loader.launch.JarLauncher
Wynik: GET / 200, Getting Started with Java on Heroku
Cache: tak, warstwy przywrócone z cache, Maven nic nie pobierał

docker rm -f java-heroku java-paketo
