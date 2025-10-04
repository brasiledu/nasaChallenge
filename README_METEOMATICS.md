# Teste da API Meteomatics - Cuiabá, MT

Este projeto contém exemplos para testar a API de clima da Meteomatics para obter dados meteorológicos em tempo real de Cuiabá, MT.

## 📋 Estrutura da URL da API

```
https://api.meteomatics.com/{validdatetime}/{parameters}/{locations}/{format}?{optionals}
```

### Parâmetros Definidos para Cuiabá

#### 1. **validdatetime**
- **Valor**: `now`
- **Descrição**: Obtém dados meteorológicos do momento atual
- **Alternativas**: 
  - Data/hora específica: `2025-10-04T12:00:00Z`
  - Range: `2025-10-04T00:00:00Z--2025-10-05T00:00:00Z:PT1H`

#### 2. **parameters**
Parâmetros meteorológicos separados por vírgula:

| Parâmetro | Descrição | Unidade |
|-----------|-----------|---------|
| `t_2m:C` | Temperatura a 2 metros | °C |
| `relative_humidity_2m:p` | Umidade relativa | % |
| `precip_1h:mm` | Precipitação na última hora | mm |
| `wind_speed_10m:ms` | Velocidade do vento a 10m | m/s |
| `wind_dir_10m:d` | Direção do vento | graus |
| `wind_gusts_10m_1h:ms` | Rajadas de vento | m/s |
| `weather_symbol_1h:idx` | Símbolo do tempo | índice |
| `pressure_msl:hPa` | Pressão ao nível do mar | hPa |
| `cloud_cover:p` | Cobertura de nuvens | % |
| `dew_point_2m:C` | Ponto de orvalho | °C |

#### 3. **locations**
- **Valor**: `-15.6014,-56.0979`
- **Descrição**: Coordenadas de Cuiabá, MT (latitude,longitude)

#### 4. **format**
- **Valor**: `json`
- **Alternativas**: `xml`, `csv`, `html`

#### 5. **optionals**
- **Valor**: `model=mix`
- **Descrição**: Usa um mix de modelos meteorológicos para melhor precisão

## 🔗 URL Completa de Exemplo

```
https://api.meteomatics.com/now/t_2m:C,relative_humidity_2m:p,precip_1h:mm,wind_speed_10m:ms,wind_dir_10m:d,wind_gusts_10m_1h:ms,weather_symbol_1h:idx,pressure_msl:hPa,cloud_cover:p,dew_point_2m:C/-15.6014,-56.0979/json?model=mix
```

## 🚀 Como Usar

### Pré-requisitos

1. **Criar conta na Meteomatics**: https://www.meteomatics.com/
2. **Obter credenciais** (usuário e senha)
3. **Instalar dependências** (para Python):
   ```bash
   pip install requests
   ```

### Opção 1: Script Python

1. Edite o arquivo `test_meteomatics_api.py`
2. Substitua `USERNAME` e `PASSWORD` com suas credenciais
3. Execute:
   ```bash
   python test_meteomatics_api.py
   ```

### Opção 2: cURL (Terminal)

Execute diretamente no terminal (substitua as credenciais):

```bash
curl -u SEU_USUARIO:SUA_SENHA \
  'https://api.meteomatics.com/now/t_2m:C,relative_humidity_2m:p,wind_speed_10m:ms/-15.6014,-56.0979/json?model=mix'
```

Para output formatado (requer `jq`):

```bash
curl -u SEU_USUARIO:SUA_SENHA \
  'https://api.meteomatics.com/now/t_2m:C,relative_humidity_2m:p,wind_speed_10m:ms/-15.6014,-56.0979/json?model=mix' | jq '.'
```

### Opção 3: Exemplos Bash

1. Torne o script executável:
   ```bash
   chmod +x meteomatics_curl_examples.sh
   ```

2. Execute para ver os exemplos:
   ```bash
   ./meteomatics_curl_examples.sh
   ```

## 📊 Exemplo de Resposta JSON

```json
{
  "version": "3.0",
  "user": "seu_usuario",
  "dateGenerated": "2025-10-04T15:30:00Z",
  "status": "OK",
  "data": [
    {
      "parameter": "t_2m:C",
      "coordinates": [
        {
          "lat": -15.6014,
          "lon": -56.0979,
          "dates": [
            {
              "date": "2025-10-04T15:30:00Z",
              "value": 32.5
            }
          ]
        }
      ]
    },
    {
      "parameter": "relative_humidity_2m:p",
      "coordinates": [
        {
          "lat": -15.6014,
          "lon": -56.0979,
          "dates": [
            {
              "date": "2025-10-04T15:30:00Z",
              "value": 65.0
            }
          ]
        }
      ]
    }
  ]
}
```

## 📚 Recursos Adicionais

- **Documentação oficial**: https://www.meteomatics.com/en/api/
- **Parâmetros disponíveis**: https://www.meteomatics.com/en/api/available-parameters/
- **Guia de início rápido**: https://www.meteomatics.com/en/api/getting-started/

## ⚠️ Notas Importantes

1. A API requer autenticação (usuário e senha)
2. Existem limites de requisições dependendo do seu plano
3. O plano gratuito pode ter restrições
4. As coordenadas devem estar no formato: latitude,longitude
5. Para múltiplos parâmetros, separe-os com vírgula (sem espaços)

## 🌡️ Outros Parâmetros Úteis

Caso queira adicionar mais parâmetros:

- `sunrise:sql` - Horário do nascer do sol
- `sunset:sql` - Horário do pôr do sol
- `uv:idx` - Índice UV
- `visibility:m` - Visibilidade em metros
- `global_rad:W` - Radiação solar global
- `prob_precip_1h:p` - Probabilidade de precipitação

## 📝 Licença

Este é um projeto de exemplo para fins educacionais.
