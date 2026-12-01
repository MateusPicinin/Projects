<?php

require_once('conexao.php');



try{

    $sql = $pdo->query("SELECT * FROM Crud_Filmes.filmes WHERE ativo = 1;");

    $dados = $sql->fetchAll(PDO::FETCH_ASSOC);
    echo json_encode($dados);   

} catch (PDOException $e) {
    http_response_code(500);
    echo json_encode(["erro" => "Erro ao buscar dados"]);
}



?>