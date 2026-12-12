// Preenche o campo de densidade ao escolher um item da lista de densidades.
// O valor é só copiado para o campo: o ingrediente guarda o número, sem ligação
// com a lista. Por isso apagar uma densidade da lista não altera ingredientes.
(function () {
  var lista = document.querySelector("[data-lista-densidades]");
  var campo = document.getElementById("id_densidade");
  if (!lista || !campo) return;

  lista.addEventListener("change", function () {
    if (lista.value) campo.value = lista.value;
  });

  // Se a pessoa digitar o valor à mão, a lista volta para "Digitar o valor abaixo".
  campo.addEventListener("input", function () {
    lista.value = "";
  });
})();
