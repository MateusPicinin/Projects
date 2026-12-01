const tabelacorpo = document.getElementById("tabelacorpo")
const titulo = document.getElementById("titulo")
const genero = document.getElementById("genero")
const ano = document.getElementById("ano")
const btn = document.getElementById("btn")
let listaFilmes = []
let idEditando = null


function getData() {
    fetch("http://localhost:8000/get-dados.php")
        .then(response => response.json())
        .then(data => {listaFilmes = data; populate(data); })
}


function populate(data) {
    let DadosMap = data.map(item => `
        <tr>
            <td>${item.id_filmes}</td>
            <td>${item.titulo}</td>
            <td>${item.genero}</td>
            <td>${item.ano_lancamento}</td>
            <td>
                <button onclick= "deletarFilme(${item.id_filmes})">Excluir</button>
                <button onclick= "atualizarFilme(${item.id_filmes})">Atualizar</button>
            </td>
        </tr>
        `).join("")
    tabelacorpo.innerHTML = DadosMap
}

btn.onclick = () => {
    const novoFilme = { titulo: titulo.value, genero: genero.value, ano_lancamento: ano.value }

    fetch("http://localhost:8000/insert-dados.php", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(novoFilme)
    })
        .then(r => r.json())
        .then(() => { getData() })

}

function deletarFilme(id) {
    const filmeDeletar = { id_filmes: id };

    fetch("http://localhost:8000/delete-dados.php", {
        method: "DELETE",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(filmeDeletar)
    })
        .then(r => r.json())
        .then(() => {

            getData();
        });
}

function atualizarFilme(id) {
    const filmeUpdate = listaFilmes.find(item => item.id_filmes == id);

    titulo.value = filmeUpdate.titulo;
    genero.value = filmeUpdate.genero;
    ano.value = filmeUpdate.ano_lancamento;
    idEditando = id;
    btn.innerText = ("Salvar Alterações")
}

btn.onclick = async () => {
    if (idEditando !== null) {
        const filmeAtualizado = { id_filmes: idEditando, titulo: titulo.value, genero: genero.value, ano_lancamento: ano.value }
        const response = await fetch("http://localhost:8000/update-dados.php", {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(filmeAtualizado)
        })
        const dados = await response.json()
        if (!response.ok) {
            alert(dados.erro)
            return;
        }
        idEditando = null
        btn.innerText = "Enviar"
        titulo.value = ''
        ano.value = ''
        genero.value = ''
        getData()
    } else {
        const novoFilme = { titulo: titulo.value, genero: genero.value, ano_lancamento: ano.value }

        const response = await fetch("http://localhost:8000/insert-dados.php", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(novoFilme)
        })
        const dados = await response.json()
        if (!response.ok) {
            alert(dados.erro)
            return;
        }
        idEditando = null
        btn.innerText = "Enviar"
        titulo.value = ''
        ano.value = ''
        genero.value = ''
        getData()
    }
}






getData()


