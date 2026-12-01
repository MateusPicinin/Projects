<?php

require_once('conexao.php');


$body = json_decode(file_get_contents("php://input"),true);


if (empty($body["titulo"]) || empty($body["genero"]) || empty($body["ano_lancamento"])){
    http_response_code(400);
    echo json_encode(["erro" => "Nenhum campo pode ser vazio"]);
    exit;
}

try{


    $sql = $pdo->prepare("INSERT INTO filmes(titulo, genero, ano_lancamento) VALUES (?, ?, ?)");

    $sql->execute([$body["titulo"], $body["genero"], $body["ano_lancamento"]]);

    echo json_encode(["success" => "success"]);
} catch (PDOException $e) {
    http_response_code(500);
    echo json_encode(["erro" => "Erro ao inserir dados"]);
    exit;
}



?>