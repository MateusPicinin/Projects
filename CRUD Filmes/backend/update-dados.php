<?php

require_once('conexao.php');

$body = json_decode(file_get_contents("php://input"), true);

if(empty($body['id_filmes']) || empty($body['titulo']) || empty($body['genero']) || empty($body['ano_lancamento'])){
    http_response_code(400);
    echo json_encode(["erro" => "O id_filmes nao pode ser nulo"]);
    exit;
}

try {

    
    $sql = $pdo->prepare("UPDATE filmes SET titulo = ?, genero = ?, ano_lancamento = ? WHERE id_filmes = ?");
    
    
    $sql->execute([
        $body["titulo"], 
        $body["genero"], 
        $body["ano_lancamento"], 
        $body["id_filmes"]
    ]);

    echo json_encode(["success" => "success"]);
} catch (PDOException $e) {
    http_response_code(500);
    echo json_encode(["erro" => "Erro na atualização dos dados"]);
    exit;
}

?>