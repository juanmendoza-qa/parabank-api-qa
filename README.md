# ParaBank API QA

Pruebas de API de transferencias y saldos sobre ParaBank en Docker.

## Levantar el entorno

    docker run -d --name parabank -p 8080:8080 parasoft/parabank
    curl.exe -X POST http://localhost:8080/parabank/services/bank/initializeDB
