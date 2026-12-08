const CLIENTE_ID = 12212

const api = (method, ruta, qs) =>
  cy
    .request({ method, url: `services/bank/${ruta}`, qs, headers: { Accept: 'application/json' } })
    .its('body')

const saldo = (cuenta) => api('GET', `accounts/${cuenta}`).its('balance')

const nuevaCuenta = () =>
  api('GET', `customers/${CLIENTE_ID}/accounts`).then((cuentas) => {
    const fondos = cuentas.reduce((a, b) => (a.balance > b.balance ? a : b))
    const datos = { customerId: CLIENTE_ID, newAccountType: 0, fromAccountId: fondos.id }
    return api('POST', 'createAccount', datos).its('id')
  })

describe('Transferencia', () => {
  let origen, destino, origenAntes, destinoAntes

  beforeEach(() => {
    nuevaCuenta().then((id) => {
      origen = id
      saldo(id).then((valor) => (origenAntes = valor))
    })
    nuevaCuenta().then((id) => {
      destino = id
      saldo(id).then((valor) => (destinoAntes = valor))
    })
    cy.iniciarSesion()
    cy.contains('h1', 'Accounts Overview').should('be.visible')
  })

  it('desde la interfaz confirma y mueve el saldo', () => {
    cy.visit('transfer.htm')
    cy.contains('#toAccountId option', destino).should('exist')

    cy.get('#amount').type('1')
    cy.get('#fromAccountId').select(String(origen))
    cy.get('#toAccountId').select(String(destino))
    cy.get('input[value=Transfer]').click()

    cy.contains('h1', 'Transfer Complete!').should('be.visible')
    cy.get('#amountResult').should('have.text', '$1.00')

    saldo(origen).then((valor) => expect(valor).to.be.closeTo(origenAntes - 1, 0.001))
    saldo(destino).then((valor) => expect(valor).to.be.closeTo(destinoAntes + 1, 0.001))
  })
    it('si el servicio falla muestra el error y no confirma', () => {
    cy.intercept('POST', '**/services_proxy/bank/transfer*', { statusCode: 500, body: {} }).as('transferir')
    cy.visit('transfer.htm')
    cy.get('#toAccountId option').should('have.length.greaterThan', 1)

    cy.get('#amount').type('1')
    cy.get('input[value=Transfer]').click()

    cy.wait('@transferir')
    cy.get('#showError').should('be.visible').and('contain', 'An internal error has occurred')
    cy.get('#showResult').should('not.be.visible')
  })
})