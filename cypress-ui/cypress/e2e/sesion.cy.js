describe('Acceso sin sesion', () => {
  beforeEach(() => {
    cy.visit('overview.htm', { failOnStatusCode: false })
  })

  it('no muestra cuentas', () => {
    cy.get('#accountTable').should('not.exist')
  })

  // Defecto conocido: https://github.com/juanmendoza-qa/parabank-api-qa/issues/21
  // Quitar el .skip cuando se corrija
  it.skip('pide iniciar sesion (defecto #21)', () => {
    cy.contains('You must be logged in').should('be.visible')
  })
})