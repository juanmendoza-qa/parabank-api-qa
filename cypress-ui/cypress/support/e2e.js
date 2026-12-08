Cypress.Commands.add('iniciarSesion', (usuario = 'john', clave = 'demo') => {
  cy.visit('index.htm')
  cy.get('#loginPanel input[name=username]').type(usuario)
  cy.get('#loginPanel input[name=password]').type(clave)
  cy.get('#loginPanel input[type=submit]').click()
})