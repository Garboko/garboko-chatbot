-- Create E-commerce schema for demonstration

-- Table clients
CREATE TABLE IF NOT EXISTS clients (
    id SERIAL PRIMARY KEY,
    nom VARCHAR(100) NOT NULL,
    prenom VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    telephone VARCHAR(20),
    date_inscription DATE DEFAULT CURRENT_DATE,
    ville VARCHAR(100),
    pays VARCHAR(100) DEFAULT 'France',
    actif BOOLEAN DEFAULT TRUE
);

-- Table categories
CREATE TABLE IF NOT EXISTS categories (
    id SERIAL PRIMARY KEY,
    nom VARCHAR(100) NOT NULL,
    description TEXT,
    parent_id INTEGER REFERENCES categories(id)
);

-- Table produits
CREATE TABLE IF NOT EXISTS produits (
    id SERIAL PRIMARY KEY,
    nom VARCHAR(255) NOT NULL,
    description TEXT,
    prix DECIMAL(10, 2) NOT NULL,
    stock INTEGER DEFAULT 0,
    categorie_id INTEGER REFERENCES categories(id),
    date_ajout DATE DEFAULT CURRENT_DATE,
    actif BOOLEAN DEFAULT TRUE
);

-- Table commandes
CREATE TABLE IF NOT EXISTS commandes (
    id SERIAL PRIMARY KEY,
    client_id INTEGER REFERENCES clients(id),
    date_commande TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    montant DECIMAL(10, 2) NOT NULL,
    statut VARCHAR(50) DEFAULT 'En attente',
    adresse_livraison TEXT,
    mode_paiement VARCHAR(50)
);

-- Table commande_items
CREATE TABLE IF NOT EXISTS commande_items (
    id SERIAL PRIMARY KEY,
    commande_id INTEGER REFERENCES commandes(id),
    produit_id INTEGER REFERENCES produits(id),
    quantite INTEGER NOT NULL,
    prix_unitaire DECIMAL(10, 2) NOT NULL,
    sous_total DECIMAL(10, 2) NOT NULL
);

-- Table employes (for HR context)
CREATE TABLE IF NOT EXISTS employes (
    id SERIAL PRIMARY KEY,
    nom VARCHAR(100) NOT NULL,
    prenom VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    poste VARCHAR(100),
    departement VARCHAR(100),
    salaire DECIMAL(10, 2),
    date_embauche DATE,
    actif BOOLEAN DEFAULT TRUE
);

-- Insert sample data

-- Clients
INSERT INTO clients (nom, prenom, email, telephone, ville, date_inscription) VALUES
('Dupont', 'Jean', 'jean.dupont@email.com', '0612345678', 'Paris', '2024-01-15'),
('Martin', 'Marie', 'marie.martin@email.com', '0623456789', 'Lyon', '2024-02-20'),
('Bernard', 'Pierre', 'pierre.bernard@email.com', '0634567890', 'Marseille', '2024-03-10'),
('Petit', 'Sophie', 'sophie.petit@email.com', '0645678901', 'Toulouse', '2024-04-05'),
('Robert', 'Luc', 'luc.robert@email.com', '0656789012', 'Nice', '2024-05-12'),
('Richard', 'Emma', 'emma.richard@email.com', '0667890123', 'Nantes', '2024-06-18'),
('Durand', 'Thomas', 'thomas.durand@email.com', '0678901234', 'Strasbourg', '2024-07-22'),
('Leroy', 'Julie', 'julie.leroy@email.com', '0689012345', 'Montpellier', '2024-08-30'),
('Moreau', 'Nicolas', 'nicolas.moreau@email.com', '0690123456', 'Bordeaux', '2024-09-14'),
('Simon', 'Laura', 'laura.simon@email.com', '0601234567', 'Lille', '2024-10-25');

-- Categories
INSERT INTO categories (nom, description) VALUES
('Électronique', 'Produits électroniques et high-tech'),
('Vêtements', 'Mode et habillement'),
('Livres', 'Livres et publications'),
('Maison', 'Articles pour la maison'),
('Sports', 'Équipements sportifs');

-- Produits
INSERT INTO produits (nom, description, prix, stock, categorie_id) VALUES
('iPhone 15', 'Smartphone Apple dernière génération', 999.99, 50, 1),
('MacBook Pro', 'Ordinateur portable Apple', 2499.99, 20, 1),
('T-shirt Basic', 'T-shirt coton 100%', 19.99, 200, 2),
('Jean Slim', 'Jean slim fit', 79.99, 100, 2),
('Harry Potter Collection', 'Collection complète Harry Potter', 89.99, 30, 3),
('Aspirateur Robot', 'Aspirateur autonome intelligent', 299.99, 25, 4),
('Vélo VTT', 'VTT tout terrain 21 vitesses', 499.99, 15, 5),
('Casque Audio', 'Casque Bluetooth haute qualité', 149.99, 75, 1),
('Robe Été', 'Robe légère été', 49.99, 80, 2),
('Table Basse', 'Table basse design moderne', 199.99, 40, 4);

-- Commandes
INSERT INTO commandes (client_id, date_commande, montant, statut, mode_paiement) VALUES
(1, '2024-11-01 10:30:00', 1049.98, 'Livrée', 'Carte bancaire'),
(2, '2024-11-05 14:15:00', 99.98, 'Livrée', 'PayPal'),
(3, '2024-11-10 09:45:00', 2499.99, 'En cours', 'Carte bancaire'),
(1, '2024-11-12 16:20:00', 149.99, 'En cours', 'Carte bancaire'),
(4, '2024-11-15 11:00:00', 579.98, 'Livrée', 'Virement'),
(5, '2024-11-18 13:30:00', 89.99, 'Livrée', 'Carte bancaire'),
(6, '2024-11-20 15:45:00', 299.99, 'En attente', 'PayPal'),
(7, '2024-11-22 10:10:00', 199.99, 'Livrée', 'Carte bancaire'),
(8, '2024-11-25 12:25:00', 999.99, 'En cours', 'Carte bancaire'),
(9, '2024-11-28 14:40:00', 49.99, 'Livrée', 'PayPal');

-- Commande items
INSERT INTO commande_items (commande_id, produit_id, quantite, prix_unitaire, sous_total) VALUES
(1, 1, 1, 999.99, 999.99),
(1, 3, 1, 19.99, 19.99),
(2, 3, 2, 19.99, 39.98),
(2, 4, 1, 79.99, 79.99),
(3, 2, 1, 2499.99, 2499.99),
(4, 8, 1, 149.99, 149.99),
(5, 7, 1, 499.99, 499.99),
(5, 4, 1, 79.99, 79.99),
(6, 5, 1, 89.99, 89.99),
(7, 6, 1, 299.99, 299.99),
(8, 10, 1, 199.99, 199.99),
(9, 1, 1, 999.99, 999.99),
(10, 9, 1, 49.99, 49.99);

-- Employes
INSERT INTO employes (nom, prenom, email, poste, departement, salaire, date_embauche, actif) VALUES
('Dupuis', 'Alexandre', 'a.dupuis@company.com', 'Développeur Senior', 'IT', 55000, '2020-03-15', TRUE),
('Moreau', 'Céline', 'c.moreau@company.com', 'Chef de Projet', 'IT', 65000, '2019-06-01', TRUE),
('Blanc', 'Marc', 'm.blanc@company.com', 'Commercial', 'Ventes', 45000, '2021-09-10', TRUE),
('Noir', 'Alice', 'a.noir@company.com', 'RH Manager', 'Ressources Humaines', 52000, '2018-11-20', TRUE),
('Vert', 'Paul', 'p.vert@company.com', 'Comptable', 'Finance', 42000, '2022-01-15', TRUE);

-- Create indexes for better performance
CREATE INDEX idx_commandes_client ON commandes(client_id);
CREATE INDEX idx_commandes_date ON commandes(date_commande);
CREATE INDEX idx_commande_items_commande ON commande_items(commande_id);
CREATE INDEX idx_commande_items_produit ON commande_items(produit_id);
CREATE INDEX idx_produits_categorie ON produits(categorie_id);

-- Create view for sales analysis
CREATE OR REPLACE VIEW vue_ventes_mensuelles AS
SELECT 
    DATE_TRUNC('month', date_commande) as mois,
    COUNT(DISTINCT id) as nombre_commandes,
    COUNT(DISTINCT client_id) as clients_uniques,
    SUM(montant) as chiffre_affaires
FROM commandes
WHERE statut = 'Livrée'
GROUP BY DATE_TRUNC('month', date_commande)
ORDER BY mois DESC;