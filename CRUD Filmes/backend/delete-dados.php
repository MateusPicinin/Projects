<?php

require_once("conexao.php");

$body = json_decode(file_get_contents("php://input"),true);

if (empty($body["id_filmes"])){
    http_response_code(400);
    echo json_encode(["erro" => "O id do filme não pode ser nulo"]);
    exit;
}

try{

    $sql = $pdo->prepare("UPDATE filmes SET ativo = 0 WHERE id_filmes = ?");

    $sql->execute([$body["id_filmes"]]);

    echo json_encode(["success" => "success"]);
}catch (PDOException $e) {
    http_response_code(500);
    echo json_encode(["erro" => "Erro ao deletar dados"]);
    exit;
}

?>