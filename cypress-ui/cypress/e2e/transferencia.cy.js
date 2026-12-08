describe('Transferencia', () => {
  beforeEach(() => {
    cy.visit('index.htm')
    cy.get('#loginPanel input[name=username]').type('john')
    cy.get('#loginPanel input[name=password]').type('demo')
    cy.get('#loginPanel input[type=submit]').click()
    cy.contains('h1', 'Accounts Overview').should('be.visible')
  })

  it('desde la interfaz muestra la confirmacion', () => {
    cy.visit('transfer.htm')
    cy.get('#toAccountId option').should('have.length.greaterThan', 1)

    cy.get('#amount').type('1')
    cy.get('#toAccountId').select(1)
    cy.get('input[value=Transfer]').click()

    cy.contains('h1', 'Transfer Complete!').should('be.visible')
    cy.get('#amountResult').should('have.text', '$1.00')
  })
})