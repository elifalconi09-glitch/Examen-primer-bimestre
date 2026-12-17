DROP DATABASE IF EXISTS capacitacion;
CREATE DATABASE capacitacion CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE capacitacion;
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

CREATE TABLE categorias (id INT PRIMARY KEY, nombre VARCHAR(60)) ENGINE=InnoDB;
INSERT INTO categorias VALUES (1,'Programación'),(2,'Datos'),(3,'Diseño');

CREATE TABLE cursos (id INT PRIMARY KEY, nombre VARCHAR(80), id_categoria INT NOT NULL, FOREIGN KEY (id_categoria) REFERENCES categorias(id)) ENGINE=InnoDB;
INSERT INTO cursos VALUES (1,'Python',1),(2,'PHP',1),(3,'Java',1),(4,'MySQL',2),(5,'Excel',2),(6,'Power BI',2),(7,'Figma',3),(8,'Blender',3),(9,'Inkscape',3);

CREATE TABLE participantes (id INT PRIMARY KEY, codigo VARCHAR(20) UNIQUE, segmento VARCHAR(30)) ENGINE=InnoDB;
INSERT INTO participantes
SELECT n, CONCAT('P', LPAD(n,4,'0')), ELT(1+(n MOD 3),'Joven','Adulto','Adulto mayor')
FROM (SELECT a.N + b.N*10 + c.N*100 + 1 AS n
      FROM (SELECT 0 AS N UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5 UNION SELECT 6 UNION SELECT 7 UNION SELECT 8 UNION SELECT 9) a,
           (SELECT 0 AS N UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5 UNION SELECT 6 UNION SELECT 7 UNION SELECT 8 UNION SELECT 9) b,
           (SELECT 0 AS N UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4) c) t
WHERE n <= 500;

CREATE TABLE sedes (id INT PRIMARY KEY, ciudad VARCHAR(50), zona VARCHAR(30)) ENGINE=InnoDB;
INSERT INTO sedes VALUES (1,'Loja','Centro'),(2,'Cariamanga','Centro'),(3,'Loja','Norte'),(4,'Catacocha','Centro'),(5,'Macará','Sur'),(6,'Cariamanga','Sur');

CREATE TABLE inscripciones (id INT PRIMARY KEY, fecha DATE NOT NULL, id_persona INT NOT NULL, id_item INT NOT NULL, id_sede INT NOT NULL, horas INT NOT NULL, precio_unitario DECIMAL(10,2) NOT NULL, costo_unitario DECIMAL(10,2) NOT NULL, estado VARCHAR(20) NOT NULL,
  FOREIGN KEY (id_persona) REFERENCES participantes(id),
  FOREIGN KEY (id_item) REFERENCES cursos(id),
  FOREIGN KEY (id_sede) REFERENCES sedes(id),
  INDEX idx_fecha (fecha), INDEX idx_estado (estado)) ENGINE=InnoDB;

CREATE TEMPORARY TABLE tmp_precios (id_item INT, precio DECIMAL(10,2), costo DECIMAL(10,2));
INSERT INTO tmp_precios VALUES (1,4.00,1.80),(2,3.00,1.50),(3,4.00,2.20),(4,3.00,1.80),(5,2.00,1.30),(6,5.00,3.50),(7,4.00,1.80),(8,5.00,2.50),(9,3.00,1.65);

CREATE TEMPORARY TABLE tmp_nums (n INT PRIMARY KEY);
INSERT INTO tmp_nums
SELECT a.N + b.N*10 + c.N*100 + d.N*1000 AS n
FROM (SELECT 0 AS N UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5 UNION SELECT 6 UNION SELECT 7 UNION SELECT 8 UNION SELECT 9) a,
     (SELECT 0 AS N UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5 UNION SELECT 6 UNION SELECT 7 UNION SELECT 8 UNION SELECT 9) b,
     (SELECT 0 AS N UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5 UNION SELECT 6 UNION SELECT 7 UNION SELECT 8 UNION SELECT 9) c,
     (SELECT 0 AS N UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5 UNION SELECT 6 UNION SELECT 7 UNION SELECT 8 UNION SELECT 9) d;

INSERT INTO inscripciones (id, fecha, id_persona, id_item, id_sede, horas, precio_unitario, costo_unitario, estado)
SELECT n+1,
       DATE_ADD('2024-01-01', INTERVAL FLOOR(n * 730 / 4451) DAY),
       1 + (n MOD 500),
       1 + ((n * 7) MOD 9),
       1 + ((n * 3) MOD 6),
       ELT(1 + (n MOD 5), 4, 8, 12, 20, 24),
       p.precio, p.costo,
       IF((n MOD 100) < 12, 'Cancelada', 'Completada')
FROM tmp_nums n
JOIN tmp_precios p ON p.id_item = 1 + ((n * 7) MOD 9)
WHERE n < 4452;

DROP TEMPORARY TABLE tmp_precios;
DROP TEMPORARY TABLE tmp_nums;
SET FOREIGN_KEY_CHECKS = 1;

SELECT COUNT(*) AS total_operaciones FROM inscripciones;
