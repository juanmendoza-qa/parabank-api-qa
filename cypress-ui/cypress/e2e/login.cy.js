const iniciarSesion = (usuario = 'john', clave = 'demo') => {
  cy.visit('index.htm')
  cy.get('#loginPanel input[name=username]').type(usuario)
  cy.get('#loginPanel input[name=password]').type(clave)
  cy.get('#loginPanel input[type=submit]').click()
}

describe('Login', () => {
  it('con credenciales validas muestra el resumen de cuentas', () => {
    iniciarSesion()

    cy.contains('h1', 'Accounts Overview').should('be.visible')
    cy.contains('a', 'Log Out').should('be.visible')
    cy.get('#accountTable tbody tr').should('have.length.greaterThan', 0)
  })

  it('con clave incorrecta se rechaza', () => {
    iniciarSesion('john', 'incorrecta')

  cy.contains('could not be verified').should('be.visible'
    cy.contains('a', 'Log Out').should('not.exist')
  })

  it('al cerrar sesion vuelve al login', () => {
    iniciarSesion()
    cy.contains('a', 'Log Out').click()

    cy.get('#loginPanel').should('be.visible')
  })
})