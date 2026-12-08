describe('Login', () => {
  it('con credenciales validas muestra el resumen de cuentas', () => {
    cy.iniciarSesion()
    cy.contains('h1', 'Accounts Overview').should('be.visible')
    cy.contains('a', 'Log Out').should('be.visible')
    cy.get('#accountTable tbody tr').should('have.length.greaterThan', 0)
  })

  it('con clave incorrecta se rechaza', () => {
    cy.iniciarSesion('john', 'incorrecta')
    cy.contains('could not be verified').should('be.visible')
    cy.contains('a', 'Log Out').should('not.exist')
  })

  it('al cerrar sesion vuelve al login', () => {
    cy.iniciarSesion()
    cy.contains('a', 'Log Out').click()
    cy.get('#loginPanel').should('be.visible')
  })
})