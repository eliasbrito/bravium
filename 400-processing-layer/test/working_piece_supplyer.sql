SELECT
        bvc.budget_created_at      AS data_criacao_orcamento
        ,bvc.budget_id              AS budget_id
        ,bvc.fipe_value           AS valor_fipe_veiculo
        ,bvc.i18n_process_type      AS tipo_de_cliente
        ,bvc.total_budget_franchise AS franquia
        ,bvc.total_budget_workforce AS total_mao_de_obra_orcamento
        ,(budgetings.piece_selling_cost) AS valor_da_peca_montadora
        ,(budgetings.selling_cost) AS valor_da_peca_liquido
        ,( budgetings.piece_selling_cost-(budgetings.piece_selling_cost*(budget_versions.discount/100.0)) ) AS valor_da_peca_oficina
        ,bvc.i18n_credential_workshop_type AS tipo_de_credenciamento_da_oficina
        ,bvc.casualty_number        AS sinistro
        ,bvc.workshop_trade         AS oficina
        ,bvc.city_name              AS cidade_oficina
        ,bvc.state_acronym          AS uf_oficina
        ,bvc.insurer_trade          AS seguradora
        ,bvc.conclusion_type_title  AS tipo_de_conclusao
        ,bvc.i18n_workshop_type AS tipo_oficina
        ,budgetings.code            AS part_number
        ,vpb.name                   AS montadora

        ,COALESCE(COALESCE(budgetings.part_name, (
          SELECT vp.name
          FROM vehicle_part_compositions vpc
          INNER JOIN vehicle_parts vp ON ( vp.id  = vpc.vehicle_part_id )
          INNER JOIN budgetings on ( budgetings.vehicle_part_composition_id = vpc.id )
          LIMIT 1
        )), budgetings.name)   AS nome_da_peca

        ,vpct.name              AS tipo_de_categoria
        ,vpct_pai.name          AS tipo_de_categoria_pai

        ,(
           SELECT vehicle_part_category_types.name
           FROM vehicle_part_category_types
           WHERE vehicle_part_category_types.lft <= vehicle_part_category_types.lft
           AND vehicle_part_category_types.rgt >= vehicle_part_category_types.rgt
           AND vehicle_part_category_types.parent_id IS NULL
           -- ORDER BY vehicle_part_category_types.lft
           LIMIT 1
        ) AS tipo_de_categoria_base

        ,budgetings.vehicle_piece_type AS tipo_da_peca

        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL THEN order_items.vehicle_piece_type
        ELSE NULL END AS tipo_da_peca_fornecida

        ,CASE
          WHEN budgetings.supplier_type = 'workshop' THEN 'Oficina'
          WHEN budgetings.supplier_type = 'insurer'  THEN 'Seguradora'
        ELSE budgetings.supplier_type END AS comprador

        ,CASE
          WHEN budgetings.supplier_type = 'workshop' THEN 'Oficina'
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NULL             THEN 'Seguradora'
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.type = 'Intermediator' THEN 'Mediadora'
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.type = 'Supplier'      THEN 'Fornecedor'
        ELSE '-' END AS canal_de_compra

        ,CASE
          --WHEN budgetings.supplier_type = 'workshop' THEN bvc.workshop_trade
          --WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NULL             THEN bvc.insurer_trade
            WHEN budgetings.supplier_type = 'insurer' AND intermediator.type = 'Intermediator' THEN intermediator.trade
          --WHEN budgetings.supplier_type = 'insurer' AND intermediator.type = 'Supplier'      THEN intermediator.trade
        ELSE '-' END AS mediador

        ,CASE
          WHEN budgetings.supplier_type = 'workshop' THEN bvc.workshop_trade
          WHEN budgetings.supplier_type = 'insurer' AND suppliers.id IS NULL             THEN bvc.insurer_trade
          WHEN budgetings.supplier_type = 'insurer' AND suppliers.id IS NOT NULL         THEN suppliers.trade
        ELSE '-' END AS fornecedor

        ,CASE
          WHEN budgetings.supplier_type = 'workshop' THEN bvc.workshop_document_identifier
          WHEN budgetings.supplier_type = 'insurer' AND suppliers.id IS NULL             THEN bvc.insurer_document_identifier
          WHEN budgetings.supplier_type = 'insurer' AND suppliers.id IS NOT NULL         THEN suppliers.document_identifier
        ELSE '-' END AS cnpj_fornecedor

        ,cities.name AS cidade_fornecedor
        ,states.acronym AS uf_fornecedor

        ,CASE
          WHEN bvc.have_any_order = TRUE THEN 'SIM' ELSE 'NAO' END AS usou_leilao
-- MUDOU AQUI
        ,(
          SELECT COUNT(1)
          FROM orders
          INNER JOIN budget_version_caches ON budget_version_caches.budget_id = orders.budget_id
        ) AS qtde_participantes_leilao

        ,(budget_versions.discount) AS desconto_pmo_oficina,
        budgetings.quantity   AS qtde_pecas

        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL 
            THEN order_items.delivery_days_response
        ELSE NULL END AS tempo_de_entreda_da_peca_prometido_dias

        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL AND order_items.time_between_approval_and_delivered IS NOT NULL
            THEN (order_items.time_between_approval_and_delivered/60/60/24.0)
        ELSE NULL END AS tempo_de_entreda_da_peca_registrado_dias

        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL AND order_items.had_bo_status = TRUE -- MUDO AQ
            THEN 'SIM'
        ELSE 'NAO' END AS peca_em_BO

        ,CASE
          WHEN budgets.inclusion_vehicle_manual = TRUE --MUDO AQ
            THEN 'SIM'
        ELSE 'NAO' END AS veiculo_de_inclusao_manual

        ,bvc.vehicle_type_name AS tipo_do_veiculo
        ,bvc.vehicle_brand_name AS marca_do_veiculo
        ,vehicles.name AS veiculo
        ,vehicle_models.name AS modelo_do_veiculo
        ,vehicle_model_years.name AS ano_modelo_do_veiculo
        ,bvc.vehicle_name AS veiculo_completo

        ,TO_CHAR(budgetings.created_at, 'MM/YYYY') AS mes_inclusao_da_peca_no_orcamento



        --
        -- COMPLEMENTO
        --
        -- ########## PENDENTE

        -- # DATA COTACAO
        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL
            THEN TO_CHAR(order_items.created_at, 'DD/MM/YYYY')
        ELSE NULL END AS data_cotacao
        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL
            THEN TO_CHAR(order_items.created_at, 'MM/YYYY')
        ELSE NULL END AS mes_cotacao

        -- # PEDIDO (ORDER_ID)
        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL
            THEN orders.id
        ELSE NULL END AS pedido_order_id

        -- # DATA PEDIDO (PIECE_SELECTED_AT)
        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL
            THEN TO_CHAR(order_items.piece_selected_at, 'DD/MM/YYYY')
        ELSE NULL END AS data_pedido
        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL
            THEN TO_CHAR(order_items.piece_selected_at, 'MM/YYYY')
        ELSE NULL END AS mes_pedido

        -- # VERSAO PEDIDO (ORDER_COMPLEMENT_ID)
        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL
            THEN order_items.order_complement_id
        ELSE NULL END AS versao_pedido_order_complement_id

        -- # DATA VERSAO PEDIDO
        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL
            THEN order_complements.created_at
        ELSE NULL END AS data_versao_pedido_order_complement_id

        -- # SUCURSAL DE FATURAMENTO (SEGURADORA)
        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL AND branches.id IS NOT NULL
            THEN branches.name
        ELSE NULL END AS sucursal
        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL AND branches.id IS NOT NULL
            THEN branches.document_identifier
        ELSE NULL END AS cnpj_sucursal
        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL AND branches.id IS NOT NULL AND branch_cities.id IS NOT NULL
            THEN branch_cities.name
        ELSE NULL END AS cidade_sucursal
        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL AND branches.id IS NOT NULL AND branch_cities.id IS NOT NULL
            THEN branch_states.acronym
        ELSE NULL END AS uf_sucursal

        -- # MARCA DO ITEM (QDO FOR ORIGINAL)
        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL
            THEN UPPER(order_items.vehicle_part_brand_manual)
        ELSE NULL END AS marca_do_item_se_original
        -- # PEDIDO ACEITA PEÇA ELEGIVEL?





        --
        -- EXTRAS
        --

        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL
            THEN order_items.reason_from_supplier_reorder
        ELSE NULL END AS motivo_recotacao

        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL
            THEN order_items.supplier_observation
        ELSE NULL END AS obs_fornecedor

        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL
            THEN order_items.supplier_bo_number
        ELSE NULL END AS numero_do_bo

        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL
            THEN order_items.origin
        ELSE NULL END AS origem

        ,bvc.total_budget_selling_cost_by_workshop AS total_liquido_pecas_oficina_orcamento
        ,bvc.total_budget_selling_cost_by_insurer AS total_liquido_pecas_seguradora_orcamento

        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL
            THEN order_items.time_between_created_and_response
        ELSE NULL END AS tempo_resposta_leilao_do_ganhador_segundos

        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL AND order_items.time_between_created_and_response IS NOT NULL
            THEN (order_items.time_between_created_and_response/60/60/24.0)
        ELSE NULL END AS tempo_resposta_leilao_do_ganhador_dias

        ,CASE
          WHEN bvc.have_any_order = TRUE -- MUDO AQ
            THEN (
              SELECT MIN(_oi.time_between_created_and_response)
              FROM order_items _oi
              INNER JOIN budgetings ON (_oi.budgeting_id = budgetings.id
              AND _oi.type = 'OrderItemInput')
              LIMIT 1
            )
        ELSE NULL END AS menor_tempo_resposta_leilao_segundos

        ,CASE
          WHEN bvc.have_any_order = TRUE --MUDO AQ
            THEN (
              SELECT (MIN(_oi.time_between_created_and_response)/60/60/24.0)
              FROM order_items _oi
              INNER JOIN budgetings ON (_oi.budgeting_id = budgetings.id
              AND _oi.type = 'OrderItemInput')
              LIMIT 1
            )
        ELSE NULL END AS menor_tempo_resposta_leilao_dias

        ,CASE
          WHEN bvc.have_any_order = TRUE --MUDO AQ
            THEN (
              SELECT MAX(_oi.time_between_created_and_response)
              FROM order_items _oi
              INNER JOIN budgetings ON (_oi.budgeting_id = budgetings.id
              AND _oi.type = 'OrderItemInput')
              LIMIT 1
            )
        ELSE NULL END AS maior_tempo_resposta_leilao_segundos

        ,CASE
          WHEN bvc.have_any_order = TRUE -- MUDO AQ
            THEN (
              SELECT (MAX(_oi.time_between_created_and_response)/60/60/24.0)
              FROM order_items _oi
              INNER JOIN budgetings ON (_oi.budgeting_id = budgetings.id
              AND _oi.type = 'OrderItemInput')
              LIMIT 1
            )
        ELSE NULL END AS maior_tempo_resposta_leilao_dias

        ,CASE
          WHEN bvc.have_any_order = TRUE --aq ,mudou
            THEN (
              SELECT MIN(_oi.price_response)
              FROM order_items _oi
              INNER JOIN budgetings ON (_oi.budgeting_id = budgetings.id
              AND _oi.type = 'OrderItemInput'
              AND _oi.price_response IS NOT NULL
              AND _oi.price_response > 0.0)
              LIMIT 1
            )
        ELSE NULL END AS menor_preco_leilao

        ,CASE
          WHEN bvc.have_any_order = TRUE -- aq mudou
            THEN (
              SELECT MAX(_oi.price_response)
              FROM order_items _oi
              INNER JOIN budgetings ON (_oi.budgeting_id = budgetings.id
              AND _oi.type = 'OrderItemInput'
              AND _oi.price_response IS NOT NULL
              AND _oi.price_response > 0.0)
              LIMIT 1
            )
        ELSE NULL END AS maior_preco_leilao

        ,CASE
            WHEN vpc.remove_install_type = 'auto_body'  THEN 'Funilaria'
            WHEN vpc.remove_install_type = 'glazing'    THEN 'Vidraçaria'
            WHEN vpc.remove_install_type = 'tapestry'   THEN 'Tapeçaria'
            WHEN vpc.remove_install_type = 'electrical' THEN 'Elétrica'
            WHEN vpc.remove_install_type = 'mechanical' THEN 'Mecânica'
        ELSE vpc.remove_install_type END AS tipo_remocao_instalacao

        ,CASE
          WHEN budgetings.supplier_type = 'insurer' AND intermediator.id IS NOT NULL
            THEN budget_invoices.number
        ELSE NULL END AS numero_nf

        -- ,(
        --     SELECT STRING_AGG(bi.number, ',') FROM budget_invoices bi WHERE bi.budget_id = bvc.budget_id AND bi.supplier_id = order_items.supplier_id AND bi.type = 'BudgetInvoicePieceByInsurerInput' 
        -- ) AS numero_das_nfs


      FROM budget_version_caches bvc
      LEFT JOIN budgets                     ON  bvc.budget_id           = budgets.id
      LEFT JOIN vehicle_compositions        ON  vehicle_compositions.id = bvc.vehicle_composition_id
      LEFT JOIN vehicle_model_years         ON  vehicle_model_years.id  = vehicle_compositions.vehicle_model_year_id
      LEFT JOIN vehicle_models              ON  vehicle_models.id       = vehicle_compositions.vehicle_model_id
      LEFT JOIN vehicles                    ON  vehicles.id             = vehicle_models.vehicle_id

      INNER JOIN budget_versions                     ON  budget_versions.id = bvc.budget_version_id
      INNER JOIN budget_version_items                ON  budget_version_items.budget_version_id = bvc.budget_version_id
      INNER JOIN budgetings                          ON  budget_version_items.budgeting_id = budgetings.id
      LEFT JOIN vehicle_pieces                       ON  budgetings.vehicle_piece_id = vehicle_pieces.id
      LEFT JOIN vehicle_part_brands vpb              ON  vehicle_pieces.vehicle_part_brand_id = vpb.id
      LEFT JOIN vehicle_parts vp                     ON  budgetings.vehicle_part_id = vp.id
      LEFT JOIN vehicle_part_categories vpc          ON  vp.vehicle_part_category_id = vpc.id
      LEFT JOIN vehicle_part_category_types vpct     ON  vpct.id = vpc.vehicle_part_category_type_id
      LEFT JOIN vehicle_part_category_types vpct_pai ON  vpct_pai.id = vpct.parent_id
      LEFT JOIN order_items                          ON  budgetings.order_item_input_id = order_items.id
                                                     AND order_items.order_item_output_id IS NULL
      LEFT JOIN accounts suppliers                   ON  order_items.supplier_id = suppliers.id
      LEFT JOIN addresses                            ON  suppliers.id = addresses.addressable_id
                                                     AND addresses.addressable_type = 'Account'
                                                     AND addresses.major = true
      LEFT JOIN states                               ON  addresses.state_id = states.id
      LEFT JOIN cities                               ON  addresses.city_id = cities.id
      LEFT JOIN orders                               ON  order_items.order_id = orders.id
      LEFT JOIN accounts intermediator               ON  orders.account_id = intermediator.id
      LEFT JOIN order_complements                    ON  order_items.order_complement_id = order_complements.id

      LEFT JOIN branches                             ON  orders.branch_id = branches.id
      LEFT JOIN addresses branch_addresses           ON  branches.id = branch_addresses.addressable_id
                                                     AND branch_addresses.addressable_type = 'Branch'
                                                     AND addresses.major = true
      LEFT JOIN states branch_states                 ON  branch_addresses.state_id = branch_states.id
      LEFT JOIN cities branch_cities                 ON  branch_addresses.city_id = branch_cities.id
      LEFT JOIN budget_invoice_items bii ON order_items.id = bii.order_item_id
      LEFT JOIN budget_invoices ON budget_invoices.id = bii.budget_invoice_id


      WHERE bvc.is_current_budget_version = TRUE -- mudou aqui 
        AND bvc.budget_created_at BETWEEN CAST('2024-01-01 00:00:00' AS TIMESTAMP) AND CAST('2024-12-01 00:00:00' AS TIMESTAMP)
        -- DE 12/22 ATE 03/23

        AND bvc.insurer_id NOT IN (
          3 -- Auto/RE - TESTE
          ,142299 -- YOUSE - Digital (Teste)
          ,130248 -- Tokio Marine - FastTrack IA [Homologação]
          ,1547 -- Seguradora Treinamento
          ,109526 -- Tokio Marine - Fast Track
          ,97180 -- Seguradora Cilia Pass
          ,139383 -- Tokio Marine - FastTrack IA
          ,130764 -- Fake Test Seguros
        --,4636 -- Sancor (bug Franquia)
        )
        AND bvc.conclusion_type_title not in (
                          'Indenização Integral',
                          'Provável Indenização Integral',
                          'Perda Total',
                          'Perda Total Validação')

        AND budgetings.exchange_used = TRUE -- mudou aq
        AND budgetings.budgeting_type = 'impact'
        AND budgetings.selling_cost IS NOT NULL
        AND budgetings.selling_cost > 0
        AND budgetings.vehicle_piece_id IS NOT NULL -- IGNORANDO INCLUSOES MANUAIS
        AND budgetings.vehicle_part_id  IS NOT NULL -- IGNORANDO INCLUSOES MANUAIS
        -- AND budgets.inclusion_vehicle_manual = false