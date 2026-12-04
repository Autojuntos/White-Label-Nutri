// Preenche o texto da frase do transgênico ao escolher uma das 3 frases.
// As sugestões vêm prontas do servidor (json_script em ficha_tabela.html).
// O texto continua editável: só é sobrescrito quando a pessoa troca a frase.
(function () {
  var dados = document.getElementById("sugestoes-frase-transgenico");
  var tipo = document.getElementById("id_fraseTransgenico");
  var texto = document.getElementById("id_textoTransgenico");
  if (!dados || !tipo || !texto) return;

  var sugestoes = JSON.parse(dados.textContent);
  tipo.addEventListener("change", function () {
    texto.value = sugestoes[tipo.value] || "";
  });
})();
