import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const BASE = __ENV.PARABANK_URL || 'http://host.docker.internal:8080/parabank/services/bank';
const CLIENTE_ID = 12212;
const JSON_HEADERS = { headers: { Accept: 'application/json' } };
const saldoConservado = new Rate('saldo_conservado');

export const options = {
  stages: [
    { duration: '10s', target: 10 },
    { duration: '40s', target: 10 },
    { duration: '10s', target: 0 },
  ],
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<500'],
    checks: ['rate>0.99'],
    saldo_conservado: ['rate==1'],
  },
};

function saldo(id) {
  return http.get(`${BASE}/accounts/${id}`, JSON_HEADERS).json('balance');
}

export function setup() {
  http.post(`${BASE}/initializeDB`);
  const cuentas = http.get(`${BASE}/customers/${CLIENTE_ID}/accounts`, JSON_HEADERS).json();
  const fondos = cuentas.sort((a, b) => b.balance - a.balance)[0].id;
  const crear = () => http.post(
    `${BASE}/createAccount?customerId=${CLIENTE_ID}&newAccountType=0&fromAccountId=${fondos}`,
    null, JSON_HEADERS).json('id');
  return { origen: crear(), destino: crear() };
}

export default function (data) {
  const t = http.post(
    `${BASE}/transfer?fromAccountId=${data.origen}&toAccountId=${data.destino}&amount=0.01`);
  check(t, { 'transferencia 200': (r) => r.status === 200 });

  const c = http.get(`${BASE}/accounts/${data.origen}`, JSON_HEADERS);
  check(c, { 'consulta 200': (r) => r.status === 200 });

  sleep(1);
}

export function teardown(data) {
  const origen = saldo(data.origen);
  const destino = saldo(data.destino);
  const centavos = Math.round((origen + destino) * 100);
  console.log(`origen=${origen} destino=${destino} suma=${centavos / 100}`);
  saldoConservado.add(centavos === 20000);
}
