# sst_rd_copyrobot
- 声帯模倣プロジェクト

## 参加者
- ozawa
- sugahara
- tsuruhisa

## git command
- <https://backlog.com/ja/git-tutorial/>
- git clone時にID/PW認証を使う場合は、PWにはTokenを使う必要がある
  - <https://qiita.com/kubochiro/items/d7e63030e06b1a5c7b0e>

| command                  | explain                             |
|--------------------------|-------------------------------------|
| git clone <https://XXX>    | localにリポジトリDL * defaultのブランチのみなので注意 |
| git pull                 | localのリポジトリ最新化                      |
| git branch               | localの現在のbranch確認                   |
| git branch XXX           | localに新たなbranch作成                   |
| git checkout -b XXX      | localのbranch切替                      |
| git add .                | 変更を加える(ファイル変更後に実施)                  |
| git status               | 状況確認                                |
| git commit -m 'XXX'      | コミット実施                              |
| git push                 | リポジトリ更新                             |
| git reset HEAD           | 直前のgit add取り消し                      |
| git reset --soft HEAD^   | 直前のコミット取り消し                         |
| git reset --hard develop | pullした状態に戻す                         |
| XXX                      | XXX                                 |

## push方法
- git diff // 変更内容確認
- git branch // 現在のbranch確認
- git add . // 変更を加える
- git status // 変更確認
- git commit -m 'XXX' // コミット実施
- git push // リポジトリ更新

## Githubリポジトリへのメンバー追加方法
- リポジトリのsettings＞Collaborators and teams＞Add teams＞eolife　にメンバー追加

## EC2 on jupyter
- name:rd_copyrobot_gpu
- vpc:vpc-e39fd584(public vpc)
- ami:Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 22.04) 20250311
- type:g4dn.xlarge
- ebs:200GiB
- role:prototype-develop-ssm-role
- sg:8888だけ特定IPのみ許可
- アクセス:jupyterlab or セッションマネージャ
  - http://X.X.X.X:8888/lab?token=XXXX
  - ipやtokenが変わったらその都度修正してください

###　EC2作成
ユーザデータに以下を書き込んで、EC2起動時にセッションマネージャのエージェントインストール
```
#!/bin/bash
mkdir /tmp/ssm
cd /tmp/ssm
wget https://s3.amazonaws.com/ec2-downloads-windows/SSMAgent/latest/debian_amd64/amazon-ssm-agent.deb
sudo dpkg -i amazon-ssm-agent.deb
sudo systemctl enable amazon-ssm-agent
```

### EC2内作業
```
セッションマネージャで接続

# ubuntuユーザに切り替え
sudo su - ubuntu
cd
pwd

# Github Repogitory Clone
git clone https://github.com/Zyphra/Zonos.git

# jupyter install & start
sudo apt install python3-pip
sudo pip install jupyterlab
sudo pip install jupyterlab-language-pack-ja-JP
jupyter --config-dir
jupyter lab --generate-config

vi /home/ubuntu/.jupyter/jupyter_lab_config.py
```
c.ServerApp.ip = '0.0.0.0'
c.ServerApp.open_browser = False
c.ServerApp.allow_remote_access = True
c.ServerApp.allow_origin = '*'
c.ExtensionApp.open_browser = False
```
jupyter lab

# notebook作成
/home/ubuntu/Zonosに移動
notebook作成
```





